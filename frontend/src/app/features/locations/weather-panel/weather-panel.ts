import { DatePipe } from '@angular/common';
import {
  Component,
  effect,
  inject,
  input,
  signal,
} from '@angular/core';
import { timeout } from 'rxjs';

import { WeatherForecast } from './weather.model';
import { WeatherService } from './weather.service';

@Component({
  selector: 'app-weather-panel',
  imports: [DatePipe],
  templateUrl: './weather-panel.html',
  styleUrl: './weather-panel.css',
})
export class WeatherPanel {
  private readonly weatherService = inject(WeatherService);

  readonly locationId = input.required<number>();

  protected readonly forecast = signal<WeatherForecast | null>(null);
  protected readonly loading = signal(false);
  protected readonly error = signal<string | null>(null);

  private readonly refreshTrigger = signal(0);

  private readonly unavailableMessage =
    'Prognoza trenutno nije dostupna. Pokušajte ponovo kasnije.';

  constructor() {
    effect((onCleanup) => {
      const id = this.locationId();

      this.refreshTrigger();

      this.loading.set(true);
      this.error.set(null);
      this.forecast.set(null);

      const subscription = this.weatherService
        .getForecast(id)
        .pipe(timeout(20000))
        .subscribe({
          next: (response) => {
            if (
              !response?.available ||
              !Array.isArray(response.days) ||
              response.days.length === 0
            ) {
              this.error.set(
                response?.message || this.unavailableMessage
              );
            } else {
              this.forecast.set(response);
            }

            this.loading.set(false);
          },
          error: () => {
            this.error.set(this.unavailableMessage);
            this.loading.set(false);
          },
        });

      onCleanup(() => subscription.unsubscribe());
    });
  }

  protected retry(): void {
    if (this.loading()) {
      return;
    }

    this.refreshTrigger.update((value) => value + 1);
  }

  protected formatValue(
    value: number | null | undefined,
    unit: string
  ): string {
    if (value == null || !Number.isFinite(value)) {
      return '—';
    }

    return `${value} ${unit}`;
  }

  protected formatPressureChange(value: number): string {
    if (!Number.isFinite(value)) {
      return '—';
    }

    return `${value > 0 ? '+' : ''}${value} hPa`;
  }
}