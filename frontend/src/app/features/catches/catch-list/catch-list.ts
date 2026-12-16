import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, effect, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { LocationCatches } from '../catch.model';
import { CatchService } from '../catch.service';
import { apiErrorMessage } from '../catch-validators';

/**
 * Lista ulova i rekordni ulov za jednu lokaciju.
 * Jovana ga ubacuje na stranicu lokacije:
 *   <app-catch-list [locationId]="location.id" />
 */
@Component({
  selector: 'app-catch-list',
  imports: [RouterLink, DatePipe, DecimalPipe],
  templateUrl: './catch-list.html',
  styleUrl: '../catches.css',
})
export class CatchList {
  private readonly catches = inject(CatchService);

  readonly locationId = input.required<number>();

  protected readonly data = signal<LocationCatches | null>(null);
  protected readonly error = signal<string | null>(null);

  constructor() {
    // Ponovo učitaj kad se promeni locationId
    effect(() => {
      const id = this.locationId();
      this.catches.listForLocation(id).subscribe({
        next: (d) => this.data.set(d),
        error: (err) => this.error.set(apiErrorMessage(err, 'Ulovi nisu dostupni.')),
      });
    });
  }
}
