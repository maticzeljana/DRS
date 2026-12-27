import { signal } from '@angular/core';
import {
  ComponentFixture,
  TestBed,
  fakeAsync,
  tick,
} from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Subject } from 'rxjs';

import { Notifications } from './notifications';
import { AuthService } from '../auth.service';
import { CatchNotification } from '../catch-notification.model';
import { RealtimeService } from '../realtime.service';

describe('Notifications', () => {
  let fixture: ComponentFixture<Notifications>;
  let newCatch$: Subject<CatchNotification>;

  const currentUser = signal<{ id: number } | null>(null);

  function makeNotification(id: number): CatchNotification {
    return {
      catch_id: id,
      location_id: 10,
      location_name: 'Dunav',
      species: 'Šaran',
      weight_kg: 4.5,
      length_cm: 62,
      message: `Novi ulov ${id} na lokaciji Dunav: Šaran (4.5 kg).`,
    };
  }

  function emit(id: number): void {
    newCatch$.next(makeNotification(id));
    fixture.detectChanges();
  }

  function cards(): NodeListOf<HTMLElement> {
    return fixture.nativeElement.querySelectorAll('.notification');
  }

  function getText(): string {
    return fixture.nativeElement.textContent.trim();
  }

  beforeEach(async () => {
    currentUser.set({ id: 1 });

    newCatch$ = new Subject<CatchNotification>();

    await TestBed.configureTestingModule({
      imports: [Notifications],
      providers: [
        provideRouter([]),
        {
          provide: AuthService,
          useValue: { currentUser },
        },
        {
          provide: RealtimeService,
          useValue: {
            newCatch$: newCatch$.asObservable(),
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(Notifications);
    fixture.detectChanges();
  });

  it('should create the component', () => {
    expect(fixture.componentInstance).toBeTruthy();
  });

  it('should initially display no notifications', () => {
    expect(cards().length).toBe(0);
  });

  it('should subscribe to catch notifications', () => {
    expect(newCatch$.observed).toBeTrue();
  });

  it('should display a received notification', () => {
    emit(1);

    expect(cards().length).toBe(1);
    expect(getText()).toContain('Novi ulov');
    expect(getText()).toContain('Dunav');
    expect(getText()).toContain('Šaran');
    expect(getText()).toContain('4.5 kg');
  });

  it('should display multiple notifications', () => {
    emit(1);
    emit(2);
    emit(3);

    expect(cards().length).toBe(3);
  });

  it('should display newest notifications first', () => {
    emit(1);
    emit(2);
    emit(3);

    expect(cards()[0].textContent).toContain('Novi ulov 3');
    expect(cards()[1].textContent).toContain('Novi ulov 2');
    expect(cards()[2].textContent).toContain('Novi ulov 1');
  });

  it('should prevent duplicate visible notifications', () => {
    emit(1);
    emit(1);
    emit(1);

    expect(cards().length).toBe(1);
  });

  it('should display at most five notifications', () => {
    for (let id = 1; id <= 10; id++) {
      emit(id);
    }

    expect(cards().length).toBe(5);
  });

  it('should remove the oldest notification when limit is exceeded', () => {
    for (let id = 1; id <= 6; id++) {
      emit(id);
    }

    expect(cards().length).toBe(5);
    expect(getText()).not.toContain('Novi ulov 1 na');
    expect(getText()).toContain('Novi ulov 6 na');
    expect(getText()).toContain('Novi ulov 2 na');
  });

  it('should dismiss a notification manually', () => {
    emit(1);

    const button: HTMLButtonElement =
      fixture.nativeElement.querySelector('.notification-close');

    button.click();
    fixture.detectChanges();

    expect(cards().length).toBe(0);
  });

  it('should dismiss only the selected notification', () => {
    emit(1);
    emit(2);

    const button = cards()[0].querySelector(
      '.notification-close'
    ) as HTMLButtonElement;

    button.click();
    fixture.detectChanges();

    expect(cards().length).toBe(1);
    expect(getText()).toContain('Novi ulov 1');
    expect(getText()).not.toContain('Novi ulov 2');
  });

  it('should automatically dismiss after eight seconds', fakeAsync(() => {
    emit(1);

    tick(7999);
    fixture.detectChanges();

    expect(cards().length).toBe(1);

    tick(1);
    fixture.detectChanges();

    expect(cards().length).toBe(0);
  }));

  it('should use independent dismissal timers', fakeAsync(() => {
    emit(1);

    tick(4000);

    emit(2);

    tick(4000);
    fixture.detectChanges();

    expect(cards().length).toBe(1);
    expect(getText()).toContain('Novi ulov 2');

    tick(4000);
    fixture.detectChanges();

    expect(cards().length).toBe(0);
  }));

  it('should not reset the timer for duplicate notifications', fakeAsync(() => {
    emit(1);

    tick(4000);

    emit(1);

    tick(4000);
    fixture.detectChanges();

    expect(cards().length).toBe(0);
  }));

  it('should cancel the timer after manual dismissal', fakeAsync(() => {
    emit(1);

    tick(2000);

    const button: HTMLButtonElement =
      fixture.nativeElement.querySelector('.notification-close');

    button.click();
    fixture.detectChanges();

    expect(cards().length).toBe(0);

    emit(1);

    tick(6000);
    fixture.detectChanges();

    expect(cards().length).toBe(1);

    tick(2000);
    fixture.detectChanges();

    expect(cards().length).toBe(0);
  }));

  it('should provide the correct location link', () => {
    emit(1);

    const link: HTMLAnchorElement =
      fixture.nativeElement.querySelector('.notification-link');

    expect(link.getAttribute('href')).toBe('/locations/10');
    expect(link.textContent).toContain('Pogledaj lokaciju');
  });

  it('should generate links for different locations', () => {
    newCatch$.next({
      ...makeNotification(1),
      location_id: 99,
    });

    fixture.detectChanges();

    const link: HTMLAnchorElement =
      fixture.nativeElement.querySelector('.notification-link');

    expect(link.getAttribute('href')).toBe('/locations/99');
  });

  it('should clear notifications on logout', () => {
    emit(1);
    emit(2);

    currentUser.set(null);
    fixture.detectChanges();

    expect(cards().length).toBe(0);
    expect(newCatch$.observed).toBeFalse();
  });

  it('should ignore notifications while logged out', () => {
    currentUser.set(null);
    fixture.detectChanges();

    emit(1);

    expect(cards().length).toBe(0);
  });

  it('should receive notifications again after login', () => {
    currentUser.set(null);
    fixture.detectChanges();

    currentUser.set({ id: 2 });
    fixture.detectChanges();

    emit(1);

    expect(cards().length).toBe(1);
  });

  it('should clear previous notifications when user changes', () => {
    emit(1);

    currentUser.set({ id: 2 });
    fixture.detectChanges();

    expect(cards().length).toBe(0);

    emit(2);

    expect(cards().length).toBe(1);
    expect(getText()).toContain('Novi ulov 2');
    expect(getText()).not.toContain('Novi ulov 1');
  });

  it('should unsubscribe when destroyed', () => {
    expect(newCatch$.observed).toBeTrue();

    fixture.destroy();

    expect(newCatch$.observed).toBeFalse();
  });

  it('should clear pending timers when destroyed', fakeAsync(() => {
    emit(1);
    emit(2);

    fixture.destroy();

    expect(newCatch$.observed).toBeFalse();

    // fakeAsync reports any remaining pending timers.
  }));

  it('should have an accessible close button', () => {
    emit(1);

    const button: HTMLButtonElement =
      fixture.nativeElement.querySelector('.notification-close');

    expect(button.getAttribute('aria-label')).toBe(
      'Zatvori obaveštenje'
    );

    expect(button.type).toBe('button');
  });

  it('should use a polite live region', () => {
    const section: HTMLElement =
      fixture.nativeElement.querySelector('.notifications');

    expect(section.getAttribute('aria-live')).toBe('polite');

    expect(section.getAttribute('aria-label')).toBe(
      'Obaveštenja'
    );
  });

  it('should render notification messages as plain text', () => {
    newCatch$.next({
      ...makeNotification(1),
      message: '<strong>Test notification</strong>',
    });

    fixture.detectChanges();

    expect(cards()[0].querySelector('strong')).toBeNull();

    expect(getText()).toContain(
      '<strong>Test notification</strong>'
    );
  });
});