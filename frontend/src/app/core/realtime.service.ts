import {
  Injectable,
  InjectionToken,
  effect,
  inject,
  signal,
} from '@angular/core';

import { Subject } from 'rxjs';
import { io } from 'socket.io-client';

import { environment } from '../../environments/environment';
import { AuthService } from './auth.service';
import { CatchNotification } from './notifications/catch-notification.model';

export const REALTIME_SOCKET = new InjectionToken<typeof io>(
  'Realtime socket factory',
  {
    providedIn: 'root',
    factory: () => io,
  }
);

@Injectable({
  providedIn: 'root',
})
export class RealtimeService {
  private readonly auth = inject(AuthService);
  private readonly openSocket = inject(REALTIME_SOCKET);

  private readonly connectedState = signal(false);

  readonly connected = this.connectedState.asReadonly();

  private readonly catchSubject = new Subject<CatchNotification>();
  private readonly roleRequestSubject = new Subject<void>();
  private readonly connectionSubject = new Subject<void>();

  readonly newCatch$ = this.catchSubject.asObservable();
  readonly newRoleRequest$ = this.roleRequestSubject.asObservable();
  readonly connected$ = this.connectionSubject.asObservable();

  constructor() {
    effect((onCleanup) => {
      const user = this.auth.currentUser();

      if (!user || !this.auth.token()) {
        this.connectedState.set(false);
        return;
      }

      const socket = this.openSocket(environment.socketUrl, {
        autoConnect: false,
        transports: ['websocket'],
        auth: (send) => send({ token: this.auth.token() }),
        reconnection: true,
        reconnectionDelay: 1000,
        reconnectionDelayMax: 10000,
      });

      const onConnect = () => {
        this.connectedState.set(true);
        this.connectionSubject.next();
      };

      const onDisconnect = () => {
        this.connectedState.set(false);
      };

      const onConnectError = () => {
        this.connectedState.set(false);
      };

      const onNewCatch = (data: unknown) => {
        if (this.isValidCatchNotification(data)) {
          this.catchSubject.next(data);
        }
      };

      const onNewRoleRequest = () => {
        this.roleRequestSubject.next();
      };
      const onRoleRequestDecided = () => {
        this.auth.refreshUser().subscribe();
      };

      socket.on('connect', onConnect);
      socket.on('disconnect', onDisconnect);
      socket.on('connect_error', onConnectError);
      socket.on('new_catch', onNewCatch);
      socket.on('role_request:new', onNewRoleRequest);
      socket.on('role_request:decided', onRoleRequestDecided);

      onCleanup(() => {
        socket.off('connect', onConnect);
        socket.off('disconnect', onDisconnect);
        socket.off('connect_error', onConnectError);
        socket.off('new_catch', onNewCatch);
        socket.off('role_request:new', onNewRoleRequest);
        socket.off('role_request:decided', onRoleRequestDecided);

        socket.disconnect();

        this.connectedState.set(false);
      });

      socket.connect();
    });
  }

  private isValidCatchNotification(
    data: unknown
  ): data is CatchNotification {
    if (!data || typeof data !== 'object') {
      return false;
    }

    const notification = data as Partial<CatchNotification>;

    return (
      typeof notification.catch_id === 'number' &&
      Number.isSafeInteger(notification.catch_id) &&
      notification.catch_id > 0 &&
      typeof notification.location_id === 'number' &&
      Number.isSafeInteger(notification.location_id) &&
      notification.location_id > 0 &&
      typeof notification.location_name === 'string' &&
      notification.location_name.trim().length > 0 &&
      typeof notification.species === 'string' &&
      notification.species.trim().length > 0 &&
      typeof notification.weight_kg === 'number' &&
      Number.isFinite(notification.weight_kg) &&
      typeof notification.length_cm === 'number' &&
      Number.isFinite(notification.length_cm) &&
      typeof notification.message === 'string' &&
      notification.message.trim().length > 0
    );
  }
}