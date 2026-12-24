import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { finalize } from 'rxjs';

import { AdminReportService } from './admin-report.service';

const FALLBACK_ERROR = 'Pravljenje izveštaja nije uspelo.';

@Component({
  selector: 'app-admin-report',
  imports: [RouterLink],
  templateUrl: './admin-report.html',
})
export class AdminReport {
  private readonly api = inject(AdminReportService);
  private readonly destroyRef = inject(DestroyRef);
  readonly loading = signal(false);
  readonly error = signal('');
  /** Adresa napravljenog PDF-a u memoriji browsera; prazno dok ga nema. */
  readonly pdfUrl = signal('');

  constructor() {
    this.destroyRef.onDestroy(() => this.release());
  }

  generate(): void {
    if (this.loading()) return;
    this.loading.set(true);
    this.error.set('');
    this.release();

    this.api.generate().pipe(
      takeUntilDestroyed(this.destroyRef),
      finalize(() => this.loading.set(false)),
    ).subscribe({
      next: pdf => this.pdfUrl.set(URL.createObjectURL(pdf)),
      error: (err: HttpErrorResponse) => void this.showError(err),
    });
  }

  /** Uz responseType 'blob' i JSON greška servera stiže kao Blob. */
  private async showError(err: HttpErrorResponse): Promise<void> {
    let message = FALLBACK_ERROR;
    if (err.error instanceof Blob) {
      try {
        message = JSON.parse(await err.error.text()).error ?? FALLBACK_ERROR;
      } catch {
        // Odgovor nije JSON (npr. greška proxy-ja), ostaje opšta poruka.
      }
    }
    this.error.set(message);
  }

  private release(): void {
    if (this.pdfUrl()) URL.revokeObjectURL(this.pdfUrl());
    this.pdfUrl.set('');
  }
}
