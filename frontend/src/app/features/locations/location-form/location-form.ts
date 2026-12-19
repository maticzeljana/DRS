import { Component, OnInit, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { AuthService } from '../../../core/auth.service';
import {
  ALLOWED_TAGS,
  DIFFICULTY_LABELS,
  Difficulty,
  LocationInput,
  WATER_TYPE_SUGGESTIONS,
} from '../location.model';
import { LocationService } from '../location.service';
import { apiErrorMessage } from '../location-utils';
import { fishList, imageProblem, integer, parseFish } from '../location-validators';

/**
 * Jedna forma za oba slučaja:
 *   /locations/new       -> dodavanje nove lokacije
 *   /locations/:id/edit  -> izmena postojeće (samo autor)
 * Slika se šalje drugim zahtevom, tek pošto je lokacija sačuvana.
 */
@Component({
  selector: 'app-location-form',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './location-form.html',
  styleUrl: '../locations.css',
})
export class LocationForm implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly locations = inject(LocationService);
  private readonly auth = inject(AuthService);

  protected readonly tagOptions = ALLOWED_TAGS;
  protected readonly waterTypes = WATER_TYPE_SUGGESTIONS;
  protected readonly difficulties = Object.entries(DIFFICULTY_LABELS) as [Difficulty, string][];

  protected readonly saving = signal(false);
  protected readonly serverError = signal<string | null>(null);
  protected readonly imageError = signal<string | null>(null);
  protected readonly loading = signal(false);

  protected readonly locked = signal(false);

  
  protected locationId: number | null = null;
  protected currentImageUrl: string | null = null;
  private imageFile: File | null = null;

  protected readonly form = this.fb.nonNullable.group({
    name: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(150)]],
    latitude: [null as number | null, [Validators.required, Validators.min(-90), Validators.max(90)]],
    longitude: [null as number | null, [Validators.required, Validators.min(-180), Validators.max(180)]],
    water_type: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(30)]],
    target_fish_text: ['', [fishList]],
    season: ['', [Validators.required, Validators.maxLength(50)]],
    time_of_day: ['', [Validators.required, Validators.maxLength(50)]],
    duration: ['', [Validators.required, Validators.maxLength(50)]],
    difficulty: ['beginner' as Difficulty, [Validators.required]],
    anglers_count: [
      null as number | null,
      [Validators.required, Validators.min(1), Validators.max(100), integer],
    ],
    equipment: ['', [Validators.required, Validators.maxLength(2000)]],
    technique: ['', [Validators.required, Validators.maxLength(2000)]],
    tags: [[] as string[]],
  });

  protected get isEdit(): boolean {
    return this.route.snapshot.paramMap.has('id');
  }

  ngOnInit(): void {
    if (!this.auth.hasRole('author')) {
      this.locked.set(true);
      this.form.disable();
      this.serverError.set('Samo autor može da dodaje ili menja lokacije.');
      return;
    }

    if (!this.isEdit) return;

    const id = Number(this.route.snapshot.paramMap.get('id'));
    this.loading.set(true);
    this.locked.set(true);
    this.form.disable();
    this.locations.get(id).subscribe({
      next: (l) => {
        
        if (this.auth.currentUser()?.id !== l.author_id) {
          this.loading.set(false);
          this.serverError.set('Samo autor lokacije može da je menja.');
          return;
        }
        this.locationId = l.id;
        this.currentImageUrl = l.image_url;
        this.form.patchValue({ ...l, target_fish_text: l.target_fish.join(', ') });
        this.form.enable();
        this.loading.set(false);
        this.locked.set(false);
      },
      error: (err) => {
        this.loading.set(false);
        this.serverError.set(apiErrorMessage(err, 'Lokacija nije pronađena.'));
      },
    });
  }

   
  protected invalid(name: keyof typeof this.form.controls): boolean {
    const c = this.form.controls[name];
    return c.invalid && (c.touched || c.dirty);
  }

  protected hasTag(tag: string): boolean {
    return this.form.controls.tags.value.includes(tag);
  }

  protected toggleTag(tag: string, event: Event): void {
    const checked = (event.target as HTMLInputElement).checked;
    const current = this.form.controls.tags.value;
    this.form.controls.tags.setValue(
      checked ? [...current.filter((t) => t !== tag), tag] : current.filter((t) => t !== tag),
    );
  }

  protected onFile(event: Event): void {
    const file = (event.target as HTMLInputElement).files?.[0] ?? null;
    this.imageFile = null;
    this.imageError.set(null);
    if (!file) return;
    const problem = imageProblem(file);
    if (problem) {
      this.imageError.set(problem);
      (event.target as HTMLInputElement).value = '';
      return;
    }
    this.imageFile = file;
  }

  protected submit(): void {
    if (this.locked() || this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.saving.set(true);
    this.serverError.set(null);

    const { target_fish_text, ...rest } = this.form.getRawValue();
    const data = { ...rest, target_fish: parseFish(target_fish_text) } as LocationInput;

    const request =
      this.locationId !== null
        ? this.locations.update(this.locationId, data)
        : this.locations.create(data);

    request.subscribe({
      next: (saved) => {
        
        this.locationId = saved.id;
        this.uploadImageThenLeave(saved.id);
      },
      error: (err) => {
        this.serverError.set(apiErrorMessage(err, 'Čuvanje nije uspelo.'));
        this.saving.set(false);
      },
    });
  }

  private uploadImageThenLeave(id: number): void {
    if (!this.imageFile) {
      this.router.navigate(['/locations', id]);
      return;
    }
    this.locations.uploadImage(id, this.imageFile).subscribe({
      next: () => this.router.navigate(['/locations', id]),
      error: (err) => {
        this.serverError.set(
          'Lokacija je sačuvana, ali slika nije: ' + apiErrorMessage(err, 'slanje nije uspelo.'),
        );
        this.saving.set(false);
      },
    });
  }
}