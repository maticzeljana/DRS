import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { LocationCard } from '../location-card/location-card';
import { Location } from '../location.model';
import { LocationService } from '../location.service';
import { apiErrorMessage } from '../location-utils';

@Component({
  selector: 'app-favorite-locations',
  imports: [RouterLink, LocationCard],
  templateUrl: './favorite-locations.html',
})
export class FavoriteLocations {
  private readonly locations = inject(LocationService);

  protected readonly items = signal<Location[]>([]);
  protected readonly loading = signal(true);
  protected readonly error = signal<string | null>(null);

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
