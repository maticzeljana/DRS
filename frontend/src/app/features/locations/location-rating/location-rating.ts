import { DecimalPipe } from '@angular/common';
import { Component, inject, input, output, signal } from '@angular/core';
import { Observable } from 'rxjs';

import { AuthService } from '../../../core/auth.service';
import { Location } from '../location.model';
import { LocationService } from '../location.service';
import { apiErrorMessage } from '../location-utils';


@Component({
  selector: 'app-location-rating',
  imports: [DecimalPipe],
  templateUrl: './location-rating.html',
  styleUrl: './location-rating.css',
})
export class LocationRating {
  private readonly locations = inject(LocationService);
  private readonly auth = inject(AuthService);

  readonly location = input.required<Location>();
  readonly updated = output<Location>();

  protected readonly stars = [1, 2, 3, 4, 5];
  protected readonly busy = signal(false);
  protected readonly error = signal<string | null>(null);

  
  protected get isAuthor(): boolean {
    return this.auth.currentUser()?.id === this.location().author_id;
  }

  protected rate(value: number): void {
    this.run(this.locations.setRating(this.location().id, value), 'Ocena nije sačuvana.');
  }

  protected clearRating(): void {
    this.run(this.locations.removeRating(this.location().id), 'Ocena nije uklonjena.');
  }

  protected toggleFavorite(): void {
    const l = this.location();
    this.run(
      l.is_favorite ? this.locations.removeFavorite(l.id) : this.locations.addFavorite(l.id),
      'Omiljene nisu izmenjene.',
    );
  }

  private run(request: Observable<Location>, fallback: string): void {
    this.busy.set(true);
    this.error.set(null);
    request.subscribe({
      next: (l) => {
        this.updated.emit(l);
        this.busy.set(false);
      },
      error: (err) => {
        this.error.set(apiErrorMessage(err, fallback));
        this.busy.set(false);
      },
    });
  }
}