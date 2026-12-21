import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { AuthService } from '../../../core/auth.service';
import { LocationCard } from '../location-card/location-card';
import { Location } from '../location.model';
import { LocationService } from '../location.service';
import { apiErrorMessage } from '../location-utils';


@Component({
  selector: 'app-location-list',
  imports: [RouterLink, LocationCard],
  templateUrl: './location-list.html',
})
export class LocationList {
  private readonly locations = inject(LocationService);
 
  protected readonly auth = inject(AuthService);
  protected readonly items = signal<Location[]>([]);
  protected readonly loading = signal(true);
  protected readonly error = signal<string | null>(null);

  /** Novu lokaciju mogu da dodaju samo autori. */
  protected canAdd(): boolean {
    return this.auth.hasRole('author');
  }

  constructor() {
    this.locations.list().subscribe({
      next: (items) => {
        this.items.set(items);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(apiErrorMessage(err, 'Lokacije nisu dostupne.'));
        this.loading.set(false);
      },
    });
  }
}