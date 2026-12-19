import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { DIFFICULTY_LABELS, Location } from '../location.model';
import { LocationService } from '../location.service';
import { apiErrorMessage } from '../location-utils';

@Component({
  selector: 'app-favorite-locations',
  imports: [RouterLink],
  templateUrl: './favorite-locations.html',
  styleUrl: '../locations.css',
})
export class FavoriteLocations {
  private readonly locations = inject(LocationService);

  protected readonly items = signal<Location[]>([]);
  protected readonly loading = signal(true);
  protected readonly error = signal<string | null>(null);
  protected readonly difficultyLabels = DIFFICULTY_LABELS;

  constructor() {
    this.locations.favorites().subscribe({
      next: (items) => {
        this.items.set(items);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(apiErrorMessage(err, 'Omiljene lokacije nisu dostupne.'));
        this.loading.set(false);
      },
    });
  }
}
