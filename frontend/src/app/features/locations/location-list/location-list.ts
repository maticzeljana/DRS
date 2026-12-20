import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { AuthService } from '../../../core/auth.service';
import { DIFFICULTY_LABELS, Location } from '../location.model';
import { LocationService } from '../location.service';
import { apiErrorMessage } from '../location-utils';


@Component({
  selector: 'app-location-list',
  imports: [RouterLink],
  templateUrl: './location-list.html',
  styleUrl: '../locations.css',
})
export class LocationList {
  private readonly locations = inject(LocationService);
 
  protected readonly auth = inject(AuthService);
  protected readonly items = signal<Location[]>([]);
  protected readonly loading = signal(true);
  protected readonly error = signal<string | null>(null);
  protected readonly difficultyLabels = DIFFICULTY_LABELS;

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