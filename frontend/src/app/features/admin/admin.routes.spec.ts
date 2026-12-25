import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { of } from 'rxjs';

import { AuthService } from '../../core/auth.service';
import { ADMIN_ROUTES } from './admin.routes';

@Component({ template: 'Page' })
class Page {}

for (const path of ['users', 'role-requests', 'statistics']) {
  describe('Admin guard /admin/' + path, () => {
    const url = '/admin/' + path;

    for (const [cached, fresh, loggedIn, expected] of [
      ['admin', 'admin', true, url],
      ['angler', 'admin', true, url],
      ['admin', 'angler', true, '/forbidden'],
      ['admin', 'author', true, '/forbidden'],
      ['admin', null, true, '/forbidden'],
      ['admin', null, false, '/auth/login'],
    ] as const) {
      it(
        `cached=${cached}, fresh=${fresh}, loggedIn=${loggedIn} -> ${expected}`,
        async () => {
          const refreshUser = jasmine.createSpy('refreshUser')
            .and.returnValue(of(fresh ? { role: fresh } : null));

          const auth = {
            refreshUser,
            hasRole: (role: string) => cached === role,
            isLoggedIn: () => loggedIn,
          };

          TestBed.configureTestingModule({
            providers: [
              { provide: AuthService, useValue: auth },
              provideRouter([
                {
                  path: 'admin',
                  children: ADMIN_ROUTES.map(route => ({
                    path: route.path,
                    canActivate: route.canActivate,
                    component: Page,
                  })),
                },
                { path: 'forbidden', component: Page },
                { path: 'auth/login', component: Page },
              ]),
            ],
          });

          const harness = await RouterTestingHarness.create();

          await harness.navigateByUrl(url);

          const router = TestBed.inject(Router);

          expect(refreshUser).toHaveBeenCalledTimes(1);

          if (expected === '/auth/login') {
            expect(router.url.split('?')[0]).toBe(expected);

            expect(
              router.parseUrl(router.url).queryParams['returnUrl']
            ).toBe(url);
          } else {
            expect(router.url).toBe(expected);
          }
        },
      );
    }
  });
}