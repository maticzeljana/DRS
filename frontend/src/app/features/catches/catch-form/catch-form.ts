import { Component, OnInit, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { CatchInput } from '../catch.model';
import { CatchService } from '../catch.service';
import { todayIso } from '../../auth/register/register.validators';
import { apiErrorMessage, imageError, notInFuture, trimmedLength } from '../catch-validators';

/**
 * Jedna forma za oba slučaja:
 *   /catches/new/:locationId  -> unos novog ulova
 *   /catches/:id/edit         -> izmena postojećeg
 */
@Component({
  selector: 'app-catch-form',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './catch-form.html',
})
export class CatchForm implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly catches = inject(CatchService);

  protected readonly today = todayIso(); // lokalni datum, ne UTC
  protected readonly saving = signal(false);
  protected readonly serverError = signal<string | null>(null);
  /** true dok se postojeći ulov učitava (samo kod izmene). */
  protected readonly loading = signal(false);
  /** true dok forma ne sme da se šalje: ulov se učitava ili učitavanje nije uspelo. */
  protected readonly locked = signal(false);

  protected readonly image = signal<File | null>(null);
  protected readonly imageMsg = signal<string | null>(null);
  protected readonly currentImageUrl = signal<string | null>(null);

  protected catchId: number | null = null;
  protected locationId: number | null = null;

  protected readonly form = this.fb.nonNullable.group({
    species: ['', [Validators.required, trimmedLength(2, 80)]],
    weight_kg: [null as number | null, [Validators.required, Validators.min(0.01), Validators.max(500)]],
    length_cm: [null as number | null, [Validators.required, Validators.min(0.1), Validators.max(1000)]],
    caught_on: [this.today, [Validators.required, notInFuture]],
  });

  ngOnInit(): void {
    const params = this.route.snapshot.paramMap;
    if (params.has('id')) {
      this.catchId = Number(params.get('id'));
      // Forma je zaključana dok ulov ne stigne, da odgovor ne prepiše ono što korisnik unese
      this.loading.set(true);
      this.locked.set(true);
      this.form.disable();
      this.catches.get(this.catchId).subscribe({
        next: (c) => {
          this.locationId = c.location_id;
          this.form.patchValue(c);
          this.currentImageUrl.set(c.image_url);
          this.form.enable();
          this.loading.set(false);
          this.locked.set(false);
        },
        error: (err) => {
          // Forma ostaje zaključana: nema šta da se menja ako ulov nije učitan
          this.loading.set(false);
          this.serverError.set(apiErrorMessage(err, 'Ulov nije pronađen.'));
        },
      });
    } else {
      this.locationId = Number(params.get('locationId'));
    }
  }

  /** true ako polje treba da prikaže grešku (korisnik ga je dirao ili je kliknuo Sačuvaj). */
  protected invalid(name: keyof typeof this.form.controls): boolean {
    const c = this.form.controls[name];
    return c.invalid && (c.touched || c.dirty);
  }

  protected onImage(event: Event): void {
    const file = (event.target as HTMLInputElement).files?.[0] ?? null;
    this.imageMsg.set(imageError(file));
    this.image.set(this.imageMsg() ? null : file);
  }

  protected submit(): void {
    if (this.locked() || this.form.invalid || this.imageMsg()) {
      this.form.markAllAsTouched();
      return;
    }
    this.saving.set(true);
    this.serverError.set(null);

    const raw = this.form.getRawValue();
    const data = { ...raw, species: raw.species.trim() } as CatchInput;
    const request =
      this.catchId !== null
        ? this.catches.update(this.catchId, data, this.image())
        : this.catches.create(this.locationId!, data, this.image());

    request.subscribe({
      next: () => this.router.navigate(['/catches/mine']),
      error: (err) => {
        this.serverError.set(apiErrorMessage(err, 'Čuvanje nije uspelo.'));
        this.saving.set(false);
      },
    });
  }
}
