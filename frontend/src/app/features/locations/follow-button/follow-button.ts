import {
  Component,
  effect,
  inject,
  input,
  signal,
} from '@angular/core';
import { Subscription } from 'rxjs';

import { AuthService } from '../../../core/auth.service';
import { LocationService } from '../location.service';
import { apiErrorMessage } from '../location-utils';

@Component({
  selector: 'app-follow-button',
  templateUrl: './follow-button.html',
  styleUrl: './follow-button.css',
})
export class FollowButton {
  private readonly locations = inject(LocationService);
  protected readonly auth = inject(AuthService);

  readonly locationId = input.required<number>();

  protected readonly following = signal<boolean | null>(null);
  protected readonly busy = signal(false);
  protected readonly error = signal<string | null>(null);

  private requests = new Subscription();

  constructor() {
    effect((onCleanup) => {
      const id = this.locationId();
      const user = this.auth.currentUser();

      this.requests = new Subscription();
      const requests = this.requests;

      onCleanup(() => requests.unsubscribe());

      this.following.set(null);
      this.busy.set(false);
      this.error.set(null);

      if (user) {
        this.loadStatus(id);
      }
    });
  }

  protected loadStatus(id: number): void {
    this.busy.set(true);
    this.error.set(null);

    this.requests.add(
      this.locations.getFollowStatus(id).subscribe({
        next: (response) => {
          this.following.set(response.following);
          this.busy.set(false);
        },
        error: (err) => {
          this.error.set(
            apiErrorMessage(
              err,
              'Greška pri učitavanju statusa praćenja.'
            )
          );
          this.busy.set(false);
        },
      })
    );
  }

  protected toggleFollow(): void {
    const following = this.following();

    if (this.busy() || following === null || !this.auth.currentUser()) {
      return;
    }

    this.busy.set(true);
    this.error.set(null);

    const request = following
      ? this.locations.unfollowLocation(this.locationId())
      : this.locations.followLocation(this.locationId());

    this.requests.add(
      request.subscribe({
        next: (response) => {
          this.following.set(response.following);
          this.busy.set(false);
        },
        error: (err) => {
          this.error.set(
            apiErrorMessage(
              err,
              'Greška pri promeni statusa praćenja.'
            )
          );
          this.busy.set(false);
        },
      })
    );
  }
}