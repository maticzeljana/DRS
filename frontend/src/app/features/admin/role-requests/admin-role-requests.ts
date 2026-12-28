import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import {
  Component,
  DestroyRef,
  InjectionToken,
  OnInit,
  inject,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { Observable, Subscription, finalize, merge } from 'rxjs';

import { RoleRequest } from '../../role-requests/role-request.model';
import { AdminRoleRequest } from '../admin-role-request.model';
import { AdminRoleRequestService } from '../admin-role-request.service';

import { RealtimeService } from '../../../core/realtime.service';


@Component({
  selector: 'app-admin-role-requests',
  imports: [RouterLink, DatePipe],
  templateUrl: './admin-role-requests.html',
  styleUrl: './admin-role-requests.css',
})
export class AdminRoleRequests implements OnInit {
  private readonly service = inject(AdminRoleRequestService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly realtime = inject(RealtimeService);
  private refresh?: Subscription;
  private refreshPending = false;

  protected readonly requests = signal<AdminRoleRequest[]>([]);
  protected readonly loading = signal(true);
  protected readonly loadFailed = signal(false);

  protected readonly error = signal<string | null>(null);
  protected readonly success = signal<string | null>(null);

  protected readonly busyId = signal<number | null>(null);
  protected readonly rejectingId = signal<number | null>(null);
  protected readonly rejectReason = signal('');

    ngOnInit(): void {
      this.load();

      merge(
        this.realtime.newRoleRequest$,
        this.realtime.connected$
      )
        .pipe(takeUntilDestroyed(this.destroyRef))
        .subscribe(() => this.syncRequests());
    }

  private syncRequests(): void {
    if (this.loading() || this.busyId() !== null) {
      this.refreshPending = true;
      return;
    }

    this.refreshPending = false;
    this.refresh?.unsubscribe();

    this.refresh = this.service.list()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (items) => {
          this.requests.set(items);

          if (this.loadFailed()) this.error.set(null);

          this.loadFailed.set(false);

          const id = this.rejectingId();

          if (id !== null && !items.some(item => item.id === id)) {
            this.cancelReject();
          }
        },
        error: () => this.error.set(
          'Osvežavanje zahteva nije uspelo. Kliknite na Osveži.',
        ),
      });
  }

  private resumeSync(): void {
    if (this.refreshPending && !this.destroyRef.destroyed) {
      this.syncRequests();
    }
  }

  protected load(): void {
    if (this.busyId() !== null) return;

    this.loading.set(true);
    this.refresh?.unsubscribe();
    this.loadFailed.set(false);
    this.error.set(null);
    this.success.set(null);
    this.cancelReject();

    this.service
      .list()
      .pipe(
        takeUntilDestroyed(this.destroyRef),
                finalize(() => {
          this.loading.set(false);
          this.resumeSync();
        }),
      )
      .subscribe({
        next: (requests) => this.requests.set(requests),
        error: (err: HttpErrorResponse) => {
          this.loadFailed.set(true);
          this.error.set(
            err.error?.error ?? 'Učitavanje zahteva nije uspelo.',
          );
        },
      });
  }

  protected approve(request: AdminRoleRequest): void {
    if (this.loading() || this.busyId() !== null) return;

    const confirmed = confirm(
      `Odobriti zahtev korisnika ${request.first_name} ${request.last_name}?`,
    );

    if (!confirmed) return;

    this.processDecision(
      request.id,
      this.service.approve(request.id),
      'Zahtev je uspešno odobren.',
    );
  }

  protected startReject(requestId: number): void {
    if (this.loading() || this.busyId() !== null) return;

    this.rejectingId.set(requestId);
    this.rejectReason.set('');
    this.error.set(null);
    this.success.set(null);
  }

  protected cancelReject(): void {
    this.rejectingId.set(null);
    this.rejectReason.set('');
  }

  protected updateReason(event: Event): void {
    const input = event.target as HTMLTextAreaElement;
    this.rejectReason.set(input.value);
  }

  protected reject(): void {
    const requestId = this.rejectingId();
    const reason = this.rejectReason().trim();

    if (
      requestId === null ||
      !reason ||
      reason.length > 2000 ||
      this.loading() ||
      this.busyId() !== null
    ) {
      return;
    }

    this.processDecision(
      requestId,
      this.service.reject(requestId, reason),
      'Zahtev je uspešno odbijen.',
    );
  }

  private processDecision(
    requestId: number,
    operation: Observable<RoleRequest>,
    successMessage: string,
  ): void {
    if (this.refresh && !this.refresh.closed) {
      this.refresh.unsubscribe();
      this.refreshPending = true;
    }
    this.busyId.set(requestId);
    this.error.set(null);
    this.success.set(null);

    operation
      .pipe(
        takeUntilDestroyed(this.destroyRef),
        finalize(() => {
          this.busyId.set(null);
          this.resumeSync();
        }),
        )
      .subscribe({
        next: () => {
          this.requests.update((items) =>
            items.filter((item) => item.id !== requestId),
          );

          if (this.rejectingId() === requestId) {
            this.cancelReject();
          }

          this.success.set(successMessage);
        },
        error: (err: HttpErrorResponse) => {
          this.error.set(
            err.error?.error ?? 'Obrada zahteva nije uspela.',
          );
        },
      });
  }
}