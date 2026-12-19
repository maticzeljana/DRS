import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import {
  Component,
  DestroyRef,
  OnInit,
  computed,
  inject,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { finalize } from 'rxjs';

import { AuthService } from '../../../core/auth.service';
import { RoleRequest } from '../role-request.model';
import { RoleRequestService } from '../role-request.service';

@Component({
  selector: 'app-role-request-page',
  imports: [RouterLink, DatePipe],
  templateUrl: './role-request-page.html',
  styleUrl: './role-request-page.css',
})
export class RoleRequestPage implements OnInit {
  private readonly service = inject(RoleRequestService);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly auth = inject(AuthService);

  protected readonly roleRequest = signal<RoleRequest | null>(null);
  protected readonly loading = signal(true);
  protected readonly submitting = signal(false);
  protected readonly loadFailed = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly canSubmit = computed(() => {
    const request = this.roleRequest();

    return (
      this.auth.hasRole('angler') &&
      !this.loading() &&
      !this.submitting() &&
      !this.loadFailed() &&
      (request === null || request.status === 'rejected')
    );
  });

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    if (this.submitting()) return;

    this.loading.set(true);
    this.loadFailed.set(false);
    this.error.set(null);

    this.service
      .getMine()
      .pipe(
        takeUntilDestroyed(this.destroyRef),
        finalize(() => this.loading.set(false)),
      )
      .subscribe({
        next: (request) => {
          this.roleRequest.set(request);

          if (
            request?.status === 'approved' &&
            this.auth.hasRole('angler')
          ) {
            void this.auth.restoreSession();
          }
        },
        error: (err: HttpErrorResponse) => {
          this.loadFailed.set(true);
          this.error.set(
            err.error?.error ?? 'Učitavanje zahteva nije uspelo.',
          );
        },
      });
  }

  protected submit(): void {
    if (!this.canSubmit()) return;

    this.submitting.set(true);
    this.error.set(null);

    this.service
      .submit()
      .pipe(
        takeUntilDestroyed(this.destroyRef),
        finalize(() => this.submitting.set(false)),
      )
      .subscribe({
        next: (request) => this.roleRequest.set(request),
        error: (err: HttpErrorResponse) => {
          this.error.set(
            err.error?.error ?? 'Slanje zahteva nije uspelo.',
          );
        },
      });
  }
}