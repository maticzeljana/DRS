import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { AuthService } from '../../../core/auth.service';
import { CatchList } from '../../catches/catch-list/catch-list';
import { CommentSection } from '../../comments/comment-section/comment-section';
import { DIFFICULTY_LABELS, Location } from '../location.model';
import { LocationService } from '../location.service';
import { LocationRating } from '../location-rating/location-rating';
import { apiErrorMessage } from '../location-utils';
import { FollowButton } from '../follow-button/follow-button';
import { WeatherPanel } from '../weather-panel/weather-panel';

/**
 * Stranica jedne lokacije (/locations/:id).
 * Tuđe komponente su ubačene na dnu: CatchList (Antonija) i CommentSection (Nina).
 */
@Component({
  selector: 'app-location-detail',
  imports: [RouterLink, CatchList, CommentSection, LocationRating, FollowButton, WeatherPanel],
  templateUrl: './location-detail.html',
  styleUrl: './location-detail.css',
})
export class LocationDetail implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly locations = inject(LocationService);
  private readonly auth = inject(AuthService);

  protected readonly location = signal<Location | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly actionError = signal<string | null>(null);
  protected readonly difficultyLabels = DIFFICULTY_LABELS;

  ngOnInit(): void {
    const id = Number(this.route.snapshot.paramMap.get('id'));
    this.locations.get(id).subscribe({
      next: (l) => this.location.set(l),
      error: (err) => this.error.set(apiErrorMessage(err, 'Lokacija nije pronađena.')),
    });
  }

  /** Dugmad Izmeni i Obriši vidi samo autor lokacije (server to svakako proverava). */
  protected get isAuthor(): boolean {
    const l = this.location();
    return l !== null && this.auth.currentUser()?.id === l.author_id;
  }

  protected remove(): void {
    const l = this.location();
    if (!l || !confirm(`Obrisati lokaciju „${l.name}“? Biće obrisani i njeni ulovi i komentari.`)) {
      return;
    }
    this.actionError.set(null);
    this.locations.delete(l.id).subscribe({
      next: () => this.router.navigate(['/locations']),
      error: (err) => this.actionError.set(apiErrorMessage(err, 'Brisanje nije uspelo.')),
    });
  }
}