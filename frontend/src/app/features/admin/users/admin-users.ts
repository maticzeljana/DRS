import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { finalize } from 'rxjs';
import { AuthService } from '../../../core/auth.service';
import { ROLE_LABELS } from '../../../core/models/user.model';
import { AdminUser, AdminUsersService } from './admin-users.service';

@Component({
  selector: 'app-admin-users',
  imports: [RouterLink],
  templateUrl: './admin-users.html',
  styles: [`
    .person { display:flex; align-items:center; justify-content:space-between;
      flex-wrap:wrap; gap:1rem; padding:1rem; margin-bottom:.75rem; }
    .person div { min-width:0; overflow-wrap:anywhere; }
    .person small { display:block; margin-top:.25rem; }
    .btn.remove { color:#962326; border:1px solid currentColor; background:white; }
    .btn.remove:hover { background:#fff1f1; }
  `],
})
export class AdminUsers implements OnInit {
  private readonly api = inject(AdminUsersService);
  private readonly destroyRef = inject(DestroyRef);
  readonly currentUser = inject(AuthService).currentUser;
  readonly roles = ROLE_LABELS;
  readonly users = signal<AdminUser[]>([]);
  readonly loading = signal(false);
  readonly deleting = signal<number | null>(null);
  readonly error = signal('');
  readonly success = signal('');

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    if (this.loading() || this.deleting() !== null) return;
    this.loading.set(true);
    this.error.set('');
    this.success.set('');
    this.api.list().pipe(
      takeUntilDestroyed(this.destroyRef),
      finalize(() => this.loading.set(false)),
    ).subscribe({
      next: users => this.users.set(users),
      error: err => this.error.set(err.error?.error ?? 'Učitavanje nije uspelo.'),
    });
  }

  remove(user: AdminUser): void {
    if (this.loading() || this.deleting() !== null || user.id === this.currentUser()?.id) return;
    if (!confirm(
      `Trajno obrisati nalog ${user.email}?\n` +
      'Biće obrisani i povezani podaci, uključujući lokacije ovog autora ' +
      'i ulove i komentare drugih korisnika na tim lokacijama. Brisanje je nepovratno.'
    )) return;

    this.deleting.set(user.id);
    this.error.set('');
    this.success.set('');
    this.api.remove(user.id).pipe(
      takeUntilDestroyed(this.destroyRef),
      finalize(() => this.deleting.set(null)),
    ).subscribe({
      next: () => {
        this.users.update(rows => rows.filter(row => row.id !== user.id));
        this.success.set(`Nalog ${user.email} je obrisan.`);
      },
      error: err => this.error.set(err.error?.error ?? 'Brisanje nije uspelo.'),
    });
  }
}