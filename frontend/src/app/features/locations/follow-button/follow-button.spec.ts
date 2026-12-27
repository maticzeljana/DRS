import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { of, Subject, throwError } from 'rxjs';

import { FollowButton } from './follow-button';
import { AuthService } from '../../../core/auth.service';
import { FollowStatus, LocationService } from '../location.service';

describe('FollowButton', () => {
  let fixture: ComponentFixture<FollowButton>;
  let locations: jasmine.SpyObj<LocationService>;

  const currentUser = signal<{ id: number } | null>(null);

  beforeEach(async () => {
    currentUser.set({ id: 1 });

    locations = jasmine.createSpyObj('LocationService', [
      'getFollowStatus',
      'followLocation',
      'unfollowLocation',
    ]);

    locations.getFollowStatus.and.returnValue(
      of({ following: false })
    );

    locations.followLocation.and.returnValue(
      of({ following: true })
    );

    locations.unfollowLocation.and.returnValue(
      of({ following: false })
    );

    await TestBed.configureTestingModule({
      imports: [FollowButton],
      providers: [
        {
          provide: LocationService,
          useValue: locations,
        },
        {
          provide: AuthService,
          useValue: { currentUser },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(FollowButton);
    fixture.componentRef.setInput('locationId', 10);
  });

  function getButton(): HTMLButtonElement {
    return fixture.nativeElement.querySelector('button');
  }

  function getText(): string {
    return fixture.nativeElement.textContent.trim();
  }

  function clickButton(): void {
    getButton().click();
    fixture.detectChanges();
  }

  it('should create the component', () => {
    fixture.detectChanges();

    expect(fixture.componentInstance).toBeTruthy();
  });

  it('should load follow status on initialization', () => {
    fixture.detectChanges();

    expect(locations.getFollowStatus).toHaveBeenCalledOnceWith(10);
  });

  it('should display follow button when not following', () => {
    fixture.detectChanges();

    expect(getButton().textContent?.trim()).toBe('Prati lokaciju');
    expect(getButton().disabled).toBeFalse();
  });

  it('should display unfollow button when already following', () => {
    locations.getFollowStatus.and.returnValue(
      of({ following: true })
    );

    fixture.detectChanges();

    expect(getButton().textContent?.trim()).toBe(
      'Prestani da pratiš'
    );
  });

  it('should follow a location successfully', () => {
    fixture.detectChanges();

    clickButton();

    expect(locations.followLocation).toHaveBeenCalledOnceWith(10);
    expect(locations.unfollowLocation).not.toHaveBeenCalled();

    expect(getButton().textContent?.trim()).toBe(
      'Prestani da pratiš'
    );
  });

  it('should unfollow a location successfully', () => {
    locations.getFollowStatus.and.returnValue(
      of({ following: true })
    );

    fixture.detectChanges();

    clickButton();

    expect(locations.unfollowLocation).toHaveBeenCalledOnceWith(10);
    expect(locations.followLocation).not.toHaveBeenCalled();

    expect(getButton().textContent?.trim()).toBe('Prati lokaciju');
  });

  it('should allow following and unfollowing repeatedly', () => {
    fixture.detectChanges();

    clickButton();
    clickButton();
    clickButton();

    expect(locations.followLocation).toHaveBeenCalledTimes(2);
    expect(locations.unfollowLocation).toHaveBeenCalledTimes(1);

    expect(getButton().textContent?.trim()).toBe(
      'Prestani da pratiš'
    );
  });

  it('should hide the component for unauthenticated users', () => {
    currentUser.set(null);

    fixture.detectChanges();

    expect(getButton()).toBeNull();
    expect(locations.getFollowStatus).not.toHaveBeenCalled();
  });

  it('should load status when a user logs in', () => {
    currentUser.set(null);
    fixture.detectChanges();

    currentUser.set({ id: 1 });
    fixture.detectChanges();

    expect(locations.getFollowStatus).toHaveBeenCalledOnceWith(10);
    expect(getButton().textContent?.trim()).toBe('Prati lokaciju');
  });

  it('should hide the button after logout', () => {
    fixture.detectChanges();

    currentUser.set(null);
    fixture.detectChanges();

    expect(getButton()).toBeNull();
  });

  it('should reload status when the location changes', () => {
    fixture.detectChanges();

    locations.getFollowStatus.and.returnValue(
      of({ following: true })
    );

    fixture.componentRef.setInput('locationId', 20);
    fixture.detectChanges();

    expect(locations.getFollowStatus).toHaveBeenCalledWith(20);
    expect(locations.getFollowStatus).toHaveBeenCalledTimes(2);

    expect(getButton().textContent?.trim()).toBe(
      'Prestani da pratiš'
    );
  });

  it('should reload status when the current user changes', () => {
    fixture.detectChanges();

    locations.getFollowStatus.and.returnValue(
      of({ following: true })
    );

    currentUser.set({ id: 2 });
    fixture.detectChanges();

    expect(locations.getFollowStatus).toHaveBeenCalledTimes(2);

    expect(getButton().textContent?.trim()).toBe(
      'Prestani da pratiš'
    );
  });

  it('should display loading state while fetching status', () => {
    const request = new Subject<FollowStatus>();

    locations.getFollowStatus.and.returnValue(
      request.asObservable()
    );

    fixture.detectChanges();

    expect(getText()).toContain('Učitavanje');
    expect(getButton()).toBeNull();

    request.next({ following: false });
    request.complete();
    fixture.detectChanges();

    expect(getButton().textContent?.trim()).toBe('Prati lokaciju');
  });

  it('should disable the button while following', () => {
    const request = new Subject<FollowStatus>();

    locations.followLocation.and.returnValue(
      request.asObservable()
    );

    fixture.detectChanges();
    clickButton();

    expect(getButton().disabled).toBeTrue();
    expect(getButton().textContent).toContain('Sačekajte');

    request.next({ following: true });
    request.complete();
    fixture.detectChanges();

    expect(getButton().disabled).toBeFalse();
  });

  it('should disable the button while unfollowing', () => {
    const request = new Subject<FollowStatus>();

    locations.getFollowStatus.and.returnValue(
      of({ following: true })
    );

    locations.unfollowLocation.and.returnValue(
      request.asObservable()
    );

    fixture.detectChanges();
    clickButton();

    expect(getButton().disabled).toBeTrue();

    request.next({ following: false });
    request.complete();
    fixture.detectChanges();

    expect(getButton().disabled).toBeFalse();
    expect(getButton().textContent?.trim()).toBe('Prati lokaciju');
  });

  it('should prevent duplicate follow requests', () => {
    const request = new Subject<FollowStatus>();

    locations.followLocation.and.returnValue(
      request.asObservable()
    );

    fixture.detectChanges();

    clickButton();
    clickButton();
    clickButton();

    expect(locations.followLocation).toHaveBeenCalledTimes(1);
  });

  it('should display an error when loading status fails', () => {
    locations.getFollowStatus.and.returnValue(
      throwError(() => ({ status: 500 }))
    );

    fixture.detectChanges();

    expect(
      fixture.nativeElement.querySelector('[role="alert"]')
    ).toBeTruthy();

    expect(getButton().textContent?.trim()).toBe('Pokušaj ponovo');
  });

  it('should retry loading status after an error', () => {
    locations.getFollowStatus.and.returnValues(
      throwError(() => ({ status: 500 })),
      of({ following: true })
    );

    fixture.detectChanges();

    clickButton();

    expect(locations.getFollowStatus).toHaveBeenCalledTimes(2);

    expect(getButton().textContent?.trim()).toBe(
      'Prestani da pratiš'
    );

    expect(
      fixture.nativeElement.querySelector('[role="alert"]')
    ).toBeNull();
  });

  it('should preserve previous state when following fails', () => {
    locations.followLocation.and.returnValue(
      throwError(() => ({ status: 500 }))
    );

    fixture.detectChanges();
    clickButton();

    expect(getButton().textContent?.trim()).toBe('Prati lokaciju');
    expect(getButton().disabled).toBeFalse();

    expect(
      fixture.nativeElement.querySelector('[role="alert"]')
    ).toBeTruthy();
  });

  it('should preserve previous state when unfollowing fails', () => {
    locations.getFollowStatus.and.returnValue(
      of({ following: true })
    );

    locations.unfollowLocation.and.returnValue(
      throwError(() => ({ status: 500 }))
    );

    fixture.detectChanges();
    clickButton();

    expect(getButton().textContent?.trim()).toBe(
      'Prestani da pratiš'
    );

    expect(getButton().disabled).toBeFalse();

    expect(
      fixture.nativeElement.querySelector('[role="alert"]')
    ).toBeTruthy();
  });

  it('should clear previous errors after a successful retry', () => {
    locations.followLocation.and.returnValues(
      throwError(() => ({ status: 500 })),
      of({ following: true })
    );

    fixture.detectChanges();
    clickButton();

    expect(
      fixture.nativeElement.querySelector('[role="alert"]')
    ).toBeTruthy();

    clickButton();

    expect(
      fixture.nativeElement.querySelector('[role="alert"]')
    ).toBeNull();

    expect(getButton().textContent?.trim()).toBe(
      'Prestani da pratiš'
    );
  });

  it('should update aria-pressed when follow status changes', () => {
    fixture.detectChanges();

    expect(getButton().getAttribute('aria-pressed')).toBe('false');

    clickButton();

    expect(getButton().getAttribute('aria-pressed')).toBe('true');

    clickButton();

    expect(getButton().getAttribute('aria-pressed')).toBe('false');
  });

  it('should ignore stale responses after location changes', () => {
    const oldRequest = new Subject<FollowStatus>();

    locations.getFollowStatus.and.returnValues(
      oldRequest.asObservable(),
      of({ following: false })
    );

    fixture.detectChanges();

    fixture.componentRef.setInput('locationId', 20);
    fixture.detectChanges();

    oldRequest.next({ following: true });
    oldRequest.complete();
    fixture.detectChanges();

    expect(getButton().textContent?.trim()).toBe('Prati lokaciju');
  });

  it('should unsubscribe from pending requests on destroy', () => {
    const request = new Subject<FollowStatus>();

    locations.getFollowStatus.and.returnValue(
      request.asObservable()
    );

    fixture.detectChanges();

    expect(request.observed).toBeTrue();

    fixture.destroy();

    expect(request.observed).toBeFalse();
  });
});