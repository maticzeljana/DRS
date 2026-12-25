import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { EMPTY, catchError, switchMap, tap } from 'rxjs';

import { LocationCard } from '../../locations/location-card/location-card';
import { apiErrorMessage } from '../../locations/location-utils';
import { AuthorProfileData } from '../author.model';
import { AuthorService } from '../author.service';

/** Javna stranica autora (/authors/:id). */
@Component({
  selector: 'app-author-profile',
  imports: [RouterLink, DatePipe, DecimalPipe, LocationCard],
  templateUrl: './author-profile.html',
  styleUrl: './author-profile.css',
})
export class AuthorProfile {
  private readonly authors = inject(AuthorService);

  readonly author = signal<AuthorProfileData | null>(null);
  readonly error = signal('');

  constructor() {
    inject(ActivatedRoute).paramMap.pipe(
      tap(() => {
        this.author.set(null);
        this.error.set('');
      }),
      // Greška se hvata unutra, da sledeća promena adrese i dalje učitava.
      switchMap(params => this.authors.get(Number(params.get('id'))).pipe(
        catchError(err => {
          this.error.set(apiErrorMessage(err, 'Učitavanje profila nije uspelo.'));
          return EMPTY;
        }),
      )),
      takeUntilDestroyed(),
    ).subscribe(author => this.author.set(author));
  }
}
