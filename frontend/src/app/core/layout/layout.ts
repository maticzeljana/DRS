import { Component, ElementRef, computed, inject, signal, viewChild } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router, RouterLink, RouterOutlet } from '@angular/router';
import { filter, map } from 'rxjs';

import { AuthService } from '../auth.service';
import { ROLE_LABELS } from '../models/user.model';
import { NAV_ITEMS, NavItem } from './nav-items';

@Component({
  selector: 'app-layout',
  imports: [RouterLink, RouterOutlet],
  templateUrl: './layout.html',
  styleUrl: './layout.css',
  host: {
    '(document:click)': 'closeAdminOutside($event)',
    '(document:keydown.escape)': 'adminOpen.set(false)',
  },
})
export class Layout {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  protected readonly user = this.auth.currentUser;
  protected readonly menuOpen = signal(false);

  private readonly url = toSignal(
    this.router.events.pipe(
      filter((e): e is NavigationEnd => e instanceof NavigationEnd),
      map((e) => e.urlAfterRedirects),
    ),
    { initialValue: this.router.url },
  );

  protected readonly items = computed(() =>
    NAV_ITEMS.filter((item) => !item.roles || this.auth.hasRole(...item.roles)),
  );

  protected readonly mainItems = computed(() => this.items().filter((item) => !item.admin));
  protected readonly adminItems = computed(() => this.items().filter((item) => item.admin));
  protected readonly adminActive = computed(() => this.adminItems().some((item) => this.isActive(item)));
  protected readonly adminOpen = signal(false);
  private readonly adminMenu = viewChild<ElementRef<HTMLElement>>('adminMenu');

  protected closeMenus(): void {
    this.menuOpen.set(false);
    this.adminOpen.set(false);
  }

  protected closeAdminOutside(event: Event): void {
    if (!this.adminMenu()?.nativeElement.contains(event.target as Node)) this.adminOpen.set(false);
  }

  protected readonly fullName = computed(() => {
    const u = this.user();
    return u ? `${u.first_name} ${u.last_name}` : '';
  });
  protected readonly imageUrl = computed(() => this.user()?.image_url ?? null);
  protected readonly initials = computed(() => {
    const u = this.user();
    return u ? `${u.first_name.charAt(0)}${u.last_name.charAt(0)}`.toUpperCase() : '';
  });
  protected readonly roleLabel = computed(() => {
    const u = this.user();
    return u ? ROLE_LABELS[u.role] : '';
  });

  protected isActive(item: NavItem): boolean {
    const path = this.url().split(/[?#]/)[0];
    if (item.excludes?.some((e) => path === e || path.startsWith(e + '/'))) return false;
    return path === item.path || path.startsWith(item.path + '/');
  }

  protected readonly onProfile = computed(() => this.url().split(/[?#]/)[0] === '/profile');

  protected logout(): void {
    this.menuOpen.set(false);
    this.auth.logout();
    void this.router.navigate(['/auth/login']);
  }
}
