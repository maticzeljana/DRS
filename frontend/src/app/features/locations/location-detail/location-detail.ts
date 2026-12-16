import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { CatchList } from '../../catches/catch-list/catch-list';
import { CommentSection } from '../../comments/comment-section/comment-section';
import { DIFFICULTY_LABELS, Location } from '../location.model';
import { LocationService } from '../location.service';
import { apiErrorMessage } from '../location-utils';

/**
 * Stranica jedne lokacije (/locations/:id).
 * Tuđe komponente su ubačene na dnu: CatchList (Antonija) i CommentSection (Nina).
 */
@Component({
  selector: 'app-location-detail',
  imports: [RouterLink, CatchList, CommentSection],
  templateUrl: './location-detail.html',
  styleUrl: '../locations.css',
})
export class LocationDetail implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly locations = inject(LocationService);

  protected readonly location = signal<Location | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly difficultyLabels = DIFFICULTY_LABELS;

  ngOnInit(): void {
    const id = Number(this.route.snapshot.paramMap.get('id'));
    this.locations.get(id).subscribe({
      next: (l) => this.location.set(l),
      error: (err) => this.error.set(apiErrorMessage(err, 'Lokacija nije pronađena.')),
    });
  }
}