import { Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';

import { DIFFICULTY_LABELS, Location } from '../location.model';

/** Kartica lokacije za liste (sve lokacije, omiljene). Cela kartica je link na stranicu lokacije. */
@Component({
  selector: 'app-location-card',
  imports: [RouterLink],
  templateUrl: './location-card.html',
  styleUrl: './location-card.css',
})
export class LocationCard {
  readonly location = input.required<Location>();

  protected readonly difficultyLabels = DIFFICULTY_LABELS;
}
