"""Circuit breaker (sopstvena implementacija, bez biblioteke), stanje u Redis-u.

Štiti aplikaciju od spoljnog API-ja koji ne radi: umesto da svaki zahtev čeka
timeout, posle nekoliko uzastopnih grešaka breaker se "otvara" i API se neko
vreme uopšte ne poziva.

    CLOSED ──(N uzastopnih grešaka)──► OPEN ──(prođe pauza)──► HALF_OPEN
      ▲                                  ▲                         │
      └────────(proba uspela)────────────┼─────────────────────────┤
                                         └──────(proba pala)───────┘

- CLOSED:    normalan rad, pozivi idu ka API-ju; greške se broje.
- OPEN:      pozivi se odbijaju odmah (bez čekanja na timeout).
- HALF_OPEN: posle pauze propušta se TAČNO JEDAN probni poziv. Uspeh zatvara
             breaker, greška ga ponovo otvara na novu pauzu.

Stanje je u Redis-u, pa ga dele sve niti i svi procesi (i više instanci servera).
Ako Redis nije dostupan, breaker propušta pozive (radi kao da je CLOSED), jer
nedostupan Redis ne sme da ugasi prognozu.
"""
import logging
import time
from typing import Callable

from backend.infra.redis import RedisError, get_redis

log = logging.getLogger(__name__)

CLOSED = "closed"
OPEN = "open"
HALF_OPEN = "half_open"


class CircuitBreaker:
    def __init__(
        self,
        name: str,
        *,
        failure_threshold: int,
        reset_seconds: int,
        redis_getter: Callable = get_redis,
        clock: Callable[[], float] = time.time,
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.reset_seconds = reset_seconds
        self._redis = redis_getter
        self._clock = clock
        self._key = f"breaker:{name}"            # hash: state, failures, opened_at
        self._trial_key = f"breaker:{name}:trial"  # brava za jedan probni poziv

    # --- čitanje stanja -------------------------------------------------------

    def _read(self) -> dict:
        data = self._redis().hgetall(self._key) or {}
        return {
            "state": data.get("state", CLOSED),
            "failures": int(data.get("failures", 0)),
            "opened_at": float(data.get("opened_at", 0)),
        }

    def state(self) -> str:
        """Trenutno stanje; OPEN posle isteka pauze postaje HALF_OPEN."""
        try:
            data = self._read()
        except RedisError:
            return CLOSED
        if data["state"] == OPEN and self._clock() - data["opened_at"] >= self.reset_seconds:
            return HALF_OPEN
        return data["state"]

    # --- odluka i ishod -------------------------------------------------------

    def allow_request(self) -> bool:
        """Sme li poziv ka API-ju sada da ide?"""
        try:
            current = self.state()
            if current == CLOSED:
                return True
            if current == OPEN:
                return False
            # HALF_OPEN: samo jedan zahtev dobija pravo na probu. SET NX je atomičan,
            # pa i kada stigne više zahteva odjednom, probu dobija tačno jedan.
            got_trial = self._redis().set(self._trial_key, "1", nx=True, ex=self.reset_seconds)
            if got_trial:
                self._redis().hset(self._key, "state", HALF_OPEN)
            return bool(got_trial)
        except RedisError:
            log.warning("Redis nije dostupan: circuit breaker %s propušta poziv.", self.name)
            return True

    def record_success(self) -> None:
        """Poziv je uspeo: breaker se zatvara i brojač grešaka se briše."""
        try:
            redis = self._redis()
            redis.hset(self._key, mapping={"state": CLOSED, "failures": 0, "opened_at": 0})
            redis.delete(self._trial_key)
        except RedisError:
            log.warning("Redis nije dostupan: uspeh za breaker %s nije zapisan.", self.name)

    def record_failure(self) -> None:
        """Poziv nije uspeo: broji grešku i po potrebi otvara breaker."""
        try:
            redis = self._redis()
            data = self._read()
            if data["state"] == HALF_OPEN:
                self._open(redis, data["failures"] + 1)  # proba pala -> nova pauza
                return
            failures = int(redis.hincrby(self._key, "failures", 1))
            if failures >= self.failure_threshold:
                self._open(redis, failures)
        except RedisError:
            log.warning("Redis nije dostupan: greška za breaker %s nije zapisana.", self.name)

    def _open(self, redis, failures: int) -> None:
        redis.hset(self._key, mapping={"state": OPEN, "failures": failures, "opened_at": self._clock()})
        redis.delete(self._trial_key)
        log.warning("Circuit breaker %s je OTVOREN posle %s grešaka.", self.name, failures)

    def reset(self) -> None:
        """Briše stanje (za testove i ručni oporavak)."""
        try:
            self._redis().delete(self._key, self._trial_key)
        except RedisError:
            pass
