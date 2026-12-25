import { Component, DestroyRef, OnInit, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { finalize } from 'rxjs';

import { AdminStats, AdminStatisticsService } from './admin-statistics.service';

@Component({
  selector: 'app-admin-statistics',
  imports: [RouterLink],
  templateUrl: './admin-statistics.html',
  styles: [`
    .stats { display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); gap:1rem; }
    .stat { display:flex; flex-direction:column; padding:1.25rem 0.75rem; }
    .stat span { white-space:nowrap; }
    .stat strong { margin-top:auto; font-size:2rem; }
    @media (max-width: 40rem) { .stats { grid-template-columns:repeat(2, minmax(0, 1fr)); } }
  `],
})
export class AdminStatistics implements OnInit {
  private readonly api = inject(AdminStatisticsService);
  private readonly destroyRef = inject(DestroyRef);
  readonly stats = signal<AdminStats | null>(null);
  readonly loading = signal(false);
  readonly error = signal('');
  readonly items = computed(() => {
    const stats = this.stats();
    return stats
      ? [
          { label: 'Ukupno korisnika', value: stats.users },
          { label: 'Autori', value: stats.authors },
          { label: 'Ribolovci', value: stats.anglers },
          { label: 'Lokacije', value: stats.locations },
        ]
      : [];
  });

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    if (this.loading()) return;
    this.loading.set(true);
    this.error.set('');
    this.api.get().pipe(
      takeUntilDestroyed(this.destroyRef),
      finalize(() => this.loading.set(false)),
    ).subscribe({
      next: stats => this.stats.set(stats),
      error: err => {
        this.stats.set(null);
        this.error.set(err.error?.error ?? 'Učitavanje statistike nije uspelo.');
      },
    });
  }
}
