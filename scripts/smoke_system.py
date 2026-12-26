
import argparse
import os
import sys

import requests

TIMEOUT = 15
failures = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global failures
    failures += not ok
    print(f"[{'OK ' if ok else 'PAD'}] {name}" + (f"  ({detail})" if detail and not ok else ""))


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke test sistema")
    parser.add_argument("--api", default="http://localhost:5000", help="adresa Engine-a")
    parser.add_argument("--client", default="http://localhost:4200", help="adresa Client-a")
    args = parser.parse_args()
    api = args.api.rstrip("/") + "/api"
    client = args.client.rstrip("/")
    password = os.getenv("SEED_PASSWORD", "Test1234!")

    def call(method, path, token=None, **kwargs):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        return requests.request(method, api + path, headers=headers, timeout=TIMEOUT, **kwargs)

    def get_ok(name, path, token, valid=lambda body: True):
        response = call("GET", path, token)
        ok = response.status_code == 200 and valid(response.json())
        check(name, ok, f"{response.status_code} {response.text[:120]}")
        return response.json() if ok else None

    check("Engine odgovara", call("GET", "/health").status_code == 200)

    tokens = {}
    for role in ("admin", "author", "angler"):
        response = call("POST", "/auth/login",
                        json={"email": f"{role}@fishing.local", "password": password})
        check(f"prijava: {role}", response.status_code == 200, response.text[:120])
        tokens[role] = response.json().get("access_token")
    if not all(tokens.values()):
        print("Bez prijave nema daljih provera. Da li je pokrenut demo-data?")
        return 1
    admin, angler = tokens["admin"], tokens["angler"]

    get_ok("moj profil", "/users/me", angler)
    locations = get_ok("lista lokacija", "/locations", angler, bool)
    if locations:
        items = locations if isinstance(locations, list) else locations.get("items", [])
        first = items[0]
        base = f"/locations/{first['id']}"
        get_ok("stranica lokacije", base, angler)
        get_ok("ulovi na lokaciji", base + "/catches", angler)
        get_ok("komentari", base + "/comments", angler)
        weather = get_ok("prognoza (odgovor)", base + "/weather", angler)
        if weather and not weather.get("days"):
            print("      napomena: prognoza trenutno nije dostupna:", weather.get("message"))
        get_ok("profil autora", f"/authors/{first['author_id']}", angler)
    get_ok("popularne lokacije (keš)", "/locations/popular", angler, bool)
    get_ok("top autori (keš)", "/authors/top", angler, bool)
    get_ok("admin statistika", "/admin/statistics", admin, lambda body: body["locations"] > 0)
    get_ok("admin lista korisnika", "/admin/users", admin, bool)
    get_ok("zahtevi za ulogu autora", "/admin/role-requests", admin)

    report = call("GET", "/admin/report", admin)
    check("PDF izveštaj", report.status_code == 200 and report.content.startswith(b"%PDF"),
          str(report.status_code))
    check("ribolovac ne može u admin deo",
          call("GET", "/admin/statistics", angler).status_code == 403)

    call("POST", "/auth/logout", angler)
    check("odjavljen token ne važi", call("GET", "/users/me", angler).status_code == 401)

    socket = requests.get(args.api.rstrip("/") + "/socket.io/?EIO=4&transport=polling",
                          headers={"Origin": client}, timeout=TIMEOUT)
    check("WebSocket server prihvata Client", socket.status_code == 200, str(socket.status_code))
    try:
        page = requests.get(client, timeout=TIMEOUT)
        check("Client se otvara", page.status_code == 200 and "<app-root" in page.text)
    except requests.RequestException as error:
        check("Client se otvara", False, type(error).__name__)

    print("\nSve provere su prošle." if not failures else f"\nPalo provera: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except requests.ConnectionError:
        print("Engine nije dostupan. Da li je backend pokrenut?")
        sys.exit(1)
