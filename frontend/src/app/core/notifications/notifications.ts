import {
  Component,
  effect,
  inject,
  signal,
} from '@angular/core';
import { RouterLink } from '@angular/router';

import { AuthService } from '../auth.service';
import { CatchNotification } from '../catch-notification.model';
import { RealtimeService } from '../realtime.service';

@Component({
  selector: 'app-notifications',
  imports: [RouterLink],
  templateUrl: './notifications.html',
  styleUrl: './notifications.css',
})
export class Notifications {
  private readonly realtime = inject(RealtimeService);
  private readonly auth = inject(AuthService);

  private readonly maxNotifications = 5;
  private readonly displayDuration = 8000;

  private readonly timers = new Map<
    number,
    ReturnType<typeof setTimeout>
  >();

  protected readonly notifications = signal<CatchNotification[]>([]);

  constructor() {
    effect((onCleanup) => {
      const user = this.auth.currentUser();

      if (!user) {
        return;
      }

      const subscription = this.realtime.newCatch$.subscribe(
        (notification) => {
          this.addNotification(notification);
        }
      );

      onCleanup(() => {
        subscription.unsubscribe();
        this.clearNotifications();
      });
    });
  }

  private addNotification(notification: CatchNotification): void {
    const current = this.notifications();

    if (current.some((item) => item.catch_id === notification.catch_id)) {
      return;
    }

    if (current.length >= this.maxNotifications) {
      const oldest = current[current.length - 1];
      this.dismiss(oldest.catch_id);
    }

    this.notifications.update((items) => [
      notification,
      ...items,
    ]);

    const timer = setTimeout(() => {
      this.dismiss(notification.catch_id);
    }, this.displayDuration);

    this.timers.set(notification.catch_id, timer);
  }

  protected dismiss(catchId: number): void {
    const timer = this.timers.get(catchId);

    if (timer !== undefined) {
      clearTimeout(timer);
      this.timers.delete(catchId);
    }

    this.notifications.update((items) =>
      items.filter((item) => item.catch_id !== catchId)
    );
  }

  private clearNotifications(): void {
    for (const timer of this.timers.values()) {
      clearTimeout(timer);
    }

    this.timers.clear();
    this.notifications.set([]);
  }
}