import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';

import { environment } from '../../environments/environment';
import { AuthService } from './auth.service';
import { CatchNotification } from './notifications/catch-notification.model';
import { REALTIME_SOCKET, RealtimeService } from './realtime.service';
import { of } from 'rxjs';

describe('RealtimeService', () => {
  let service: RealtimeService;
  let socket: jasmine.SpyObj<any>;
  let openSocket: jasmine.Spy;
  let token: jasmine.Spy;
  let refreshUser: jasmine.Spy;

  const currentUser = signal<{ id: number } | null>(null);

  const notification: CatchNotification = {
    catch_id: 42,
    location_id: 10,
    location_name: 'Dunav',
    species: 'Šaran',
    weight_kg: 4.5,
    length_cm: 62,
    message: 'Novi ulov na lokaciji Dunav: Šaran (4.5 kg).',
  };

  function receive(event: string, data?: unknown): void {
    const listener = socket.on.calls.allArgs().find(
      ([name]: any[]) => name === event
    );

    if (!listener) {
      throw new Error(`Missing listener for ${event}`);
    }

    listener[1](data);
  }

  function initialize(): void {
    service = TestBed.inject(RealtimeService);
    TestBed.flushEffects();
  }

  beforeEach(() => {
    currentUser.set({ id: 1 });

    token = jasmine.createSpy('token').and.returnValue('test-jwt');
    refreshUser = jasmine.createSpy('refreshUser').and.returnValue(
      of({ id: 1, role: 'author' })
    );

    socket = jasmine.createSpyObj('socket', [
      'on',
      'off',
      'connect',
      'disconnect',
    ]);

    openSocket = jasmine.createSpy('openSocket').and.returnValue(socket);

    TestBed.configureTestingModule({
      providers: [
        RealtimeService,
        {
          provide: AuthService,
          useValue: {
            currentUser,
            token,
            refreshUser,
          },
        },
        {
          provide: REALTIME_SOCKET,
          useValue: openSocket,
        },
      ],
    });
  });

  it('should create the service', () => {
    initialize();

    expect(service).toBeTruthy();
  });

  it('should connect for an authenticated user', () => {
    initialize();

    expect(openSocket).toHaveBeenCalledTimes(1);
    expect(socket.connect).toHaveBeenCalledTimes(1);
  });

  it('should not connect when the user is logged out', () => {
    currentUser.set(null);

    initialize();

    expect(openSocket).not.toHaveBeenCalled();
    expect(service.connected()).toBeFalse();
  });

  it('should not connect without a token', () => {
    token.and.returnValue(null);

    initialize();

    expect(openSocket).not.toHaveBeenCalled();
    expect(service.connected()).toBeFalse();
  });

  it('should use the configured WebSocket URL', () => {
    initialize();

    expect(openSocket).toHaveBeenCalledWith(
      environment.socketUrl,
      jasmine.any(Object)
    );
  });

  it('should configure WebSocket transport and reconnection', () => {
    initialize();

    const options = openSocket.calls.mostRecent().args[1];

    expect(options.autoConnect).toBeFalse();
    expect(options.transports).toEqual(['websocket']);
    expect(options.reconnection).toBeTrue();
    expect(options.reconnectionDelay).toBe(1000);
    expect(options.reconnectionDelayMax).toBe(10000);
  });

  it('should provide the JWT during authentication', () => {
    initialize();

    const options = openSocket.calls.mostRecent().args[1];
    const send = jasmine.createSpy('send');

    options.auth(send);

    expect(send).toHaveBeenCalledWith({
      token: 'test-jwt',
    });
  });

  it('should use the latest JWT during reconnection', () => {
    initialize();

    const options = openSocket.calls.mostRecent().args[1];
    const send = jasmine.createSpy('send');

    token.and.returnValue('updated-jwt');

    options.auth(send);

    expect(send).toHaveBeenCalledWith({
      token: 'updated-jwt',
    });
  });

  it('should register all required event listeners', () => {
    initialize();

    for (const event of [
      'connect',
      'disconnect',
      'connect_error',
      'new_catch',
      'role_request:new',
      'role_request:decided',
    ]) {
      expect(socket.on).toHaveBeenCalledWith(
        event,
        jasmine.any(Function)
      );
    }
  });

  it('should update connection state on connect', () => {
    initialize();

    expect(service.connected()).toBeFalse();

    receive('connect');

    expect(service.connected()).toBeTrue();
  });

  it('should update connection state on disconnect', () => {
    initialize();

    receive('connect');
    receive('disconnect');

    expect(service.connected()).toBeFalse();
  });

  it('should update connection state on connection error', () => {
    initialize();

    receive('connect');
    receive('connect_error');

    expect(service.connected()).toBeFalse();
  });

  it('should publish connection events after reconnecting', () => {
    initialize();

    const listener = jasmine.createSpy('listener');

    service.connected$.subscribe(listener);

    receive('connect');
    receive('disconnect');
    receive('connect');

    expect(listener).toHaveBeenCalledTimes(2);
    expect(service.connected()).toBeTrue();
  });

  it('should publish valid catch notifications', () => {
    initialize();

    const listener = jasmine.createSpy('listener');

    service.newCatch$.subscribe(listener);

    receive('new_catch', notification);

    expect(listener).toHaveBeenCalledOnceWith(notification);
  });

  it('should publish new role request events', () => {
    initialize();

    const listener = jasmine.createSpy('listener');

    service.newRoleRequest$.subscribe(listener);

    receive('role_request:new');

    expect(listener).toHaveBeenCalledTimes(1);
  });

  it('should keep catch and role request events separate', () => {
    initialize();

    const catchListener = jasmine.createSpy('catchListener');
    const roleListener = jasmine.createSpy('roleListener');

    service.newCatch$.subscribe(catchListener);
    service.newRoleRequest$.subscribe(roleListener);

    receive('new_catch', notification);

    expect(catchListener).toHaveBeenCalledTimes(1);
    expect(roleListener).not.toHaveBeenCalled();

    receive('role_request:new');

    expect(roleListener).toHaveBeenCalledTimes(1);
    expect(catchListener).toHaveBeenCalledTimes(1);
  });

  it('should support multiple subscribers', () => {
    initialize();

    const first = jasmine.createSpy('first');
    const second = jasmine.createSpy('second');

    service.newCatch$.subscribe(first);
    service.newCatch$.subscribe(second);

    receive('new_catch', notification);

    expect(first).toHaveBeenCalledWith(notification);
    expect(second).toHaveBeenCalledWith(notification);
  });

  it('should connect after login', () => {
    currentUser.set(null);

    initialize();

    currentUser.set({ id: 1 });
    TestBed.flushEffects();

    expect(openSocket).toHaveBeenCalledTimes(1);
    expect(socket.connect).toHaveBeenCalledTimes(1);
  });

  it('should disconnect after logout', () => {
    initialize();

    receive('connect');

    currentUser.set(null);
    TestBed.flushEffects();

    expect(socket.disconnect).toHaveBeenCalledTimes(1);
    expect(service.connected()).toBeFalse();
  });

  it('should remove event listeners on logout', () => {
    initialize();

    currentUser.set(null);
    TestBed.flushEffects();

    for (const event of [
      'connect',
      'disconnect',
      'connect_error',
      'new_catch',
      'role_request:new',
      'role_request:decided',
    ]) {
      expect(socket.off).toHaveBeenCalledWith(
        event,
        jasmine.any(Function)
      );
    }
  });

  it('should reconnect when the authenticated user changes', () => {
    initialize();

    currentUser.set({ id: 2 });
    TestBed.flushEffects();

    expect(socket.disconnect).toHaveBeenCalledTimes(1);
    expect(openSocket).toHaveBeenCalledTimes(2);
    expect(socket.connect).toHaveBeenCalledTimes(2);
  });

  it('should share one service instance', () => {
    initialize();

    const secondInstance = TestBed.inject(RealtimeService);

    expect(secondInstance).toBe(service);
    expect(openSocket).toHaveBeenCalledTimes(1);
  });

  const invalidNotifications: [string, unknown][] = [
    ['null', null],
    ['undefined', undefined],
    ['string', 'invalid'],
    ['empty object', {}],
    ['array', []],
    ['missing catch ID', { ...notification, catch_id: undefined }],
    ['negative catch ID', { ...notification, catch_id: -1 }],
    ['zero catch ID', { ...notification, catch_id: 0 }],
    ['decimal catch ID', { ...notification, catch_id: 1.5 }],
    ['invalid location ID', { ...notification, location_id: -1 }],
    ['string location ID', { ...notification, location_id: '10' }],
    ['empty location name', { ...notification, location_name: '' }],
    ['empty species', { ...notification, species: '   ' }],
    ['invalid weight', { ...notification, weight_kg: NaN }],
    ['infinite weight', { ...notification, weight_kg: Infinity }],
    ['invalid length', { ...notification, length_cm: '62' }],
    ['empty message', { ...notification, message: '' }],
    ['missing message', { ...notification, message: undefined }],
  ];

  for (const [description, payload] of invalidNotifications) {
    it(`should reject notification with ${description}`, () => {
      initialize();

      const listener = jasmine.createSpy('listener');

      service.newCatch$.subscribe(listener);

      receive('new_catch', payload);

      expect(listener).not.toHaveBeenCalled();
    });
  }
    it('should refresh the current user when a role request is decided', () => {
    initialize();

    receive('role_request:decided', { id: 42 });

    expect(refreshUser).toHaveBeenCalledTimes(1);
  });

  it('should refresh the current user for each role request decision', () => {
    initialize();

    receive('role_request:decided', { id: 42 });
    receive('role_request:decided', { id: 43 });

    expect(refreshUser).toHaveBeenCalledTimes(2);
  });

  it('should not refresh the current user for new role requests', () => {
    initialize();

    receive('role_request:new', { id: 42 });

    expect(refreshUser).not.toHaveBeenCalled();
  });

  it('should not publish an admin notification for a role request decision', () => {
    initialize();

    const listener = jasmine.createSpy('listener');

    service.newRoleRequest$.subscribe(listener);

    receive('role_request:decided', { id: 42 });

    expect(listener).not.toHaveBeenCalled();
    expect(refreshUser).toHaveBeenCalledTimes(1);
  });
});