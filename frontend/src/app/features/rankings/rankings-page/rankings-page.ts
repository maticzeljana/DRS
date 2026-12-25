import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { apiErrorMessage } from '../../locations/location-utils';
import { PopularLocation, TopAuthor } from '../ranking.model';
import { RankingService } from '../ranking.service';


@Component({
  selector: 'app-rankings-page',
  imports: [RouterLink],
  templateUrl: './rankings-page.html',
  
  styleUrls: ['../../locations/location-card/location-card.css', './rankings-page.css'],
})
export class RankingsPage {
  private readonly rankings = inject(RankingService);

  protected readonly locations = signal<PopularLocation[]>([]);
  protected readonly locationsLoading = signal(true);
  protected readonly locationsError = signal<string | null>(null);

  protected readonly authors = signal<TopAuthor[]>([]);
  protected readonly authorsLoading = signal(true);
  protected readonly authorsError = signal<string | null>(null);

  constructor() {
    this.rankings.popularLocations().subscribe({
      next: (items) => {
        this.locations.set(items);
        this.locationsLoading.set(false);
      },
      error: (err) => {
        this.locationsError.set(apiErrorMessage(err, 'Popularne lokacije nisu dostupne.'));
        this.locationsLoading.set(false);
      },
    });
    this.rankings.topAuthors().subscribe({
      next: (items) => {
        this.authors.set(items);
        this.authorsLoading.set(false);
      },
      error: (err) => {
        this.authorsError.set(apiErrorMessage(err, 'Lista autora nije dostupna.'));
        this.authorsLoading.set(false);
      },
    });
  }
}
