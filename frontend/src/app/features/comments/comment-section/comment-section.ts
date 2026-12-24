import { DatePipe } from '@angular/common';
import { Component, effect, inject, input, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { AuthService } from '../../../core/auth.service';
import { Comment } from '../comment.model';
import { CommentService } from '../comment.service';
import { imageError, trimmedLength } from '../../catches/catch-validators';

/**
 * Komentari jedne lokacije: lista + forma za novi komentar.
 * Jovana ga ubacuje na stranicu lokacije:
 *   <app-comment-section [locationId]="location.id" />
 */
@Component({
  selector: 'app-comment-section',
  imports: [ReactiveFormsModule, DatePipe],
  templateUrl: './comment-section.html',
  styleUrl: './comment-section.css',
})
export class CommentSection {
  private readonly fb = inject(FormBuilder);
  private readonly comments = inject(CommentService);
  private readonly auth = inject(AuthService);

  readonly locationId = input.required<number>();

  protected readonly items = signal<Comment[]>([]);
  protected readonly error = signal<string | null>(null);
  /** null dok se učitava, true kad je lista stigla, false ako učitavanje nije uspelo. */
  protected readonly loaded = signal<boolean | null>(null);
  protected readonly loadError = signal<string | null>(null);
  protected readonly sending = signal(false);
  protected readonly image = signal<File | null>(null);
  protected readonly imageMsg = signal<string | null>(null);

  protected readonly form = this.fb.nonNullable.group({
    title: ['', [Validators.required, trimmedLength(2, 120)]],
    text: ['', [Validators.required, trimmedLength(1, 2000)]],
  });

  /** Id prijavljenog korisnika (za dugme „Obriši“ na sopstvenim komentarima). */
  protected get myId(): number | null {
    return this.auth.currentUser()?.id ?? null;
  }

  constructor() {
    effect(() => this.load(this.locationId()));
  }

  private load(locationId: number): void {
    this.loaded.set(null);
    this.comments.listForLocation(locationId).subscribe({
      next: (list) => {
        this.items.set(list);
        this.loaded.set(true);
      },
      error: (err) => {
        this.loadError.set(err?.error?.error ?? 'Komentari nisu dostupni.');
        this.loaded.set(false);
      },
    });
  }

  protected invalid(name: 'title' | 'text'): boolean {
    const c = this.form.controls[name];
    return c.invalid && (c.touched || c.dirty);
  }

  protected onImage(event: Event): void {
    const file = (event.target as HTMLInputElement).files?.[0] ?? null;
    this.imageMsg.set(imageError(file));
    this.image.set(this.imageMsg() ? null : file);
  }

  protected submit(fileInput: HTMLInputElement): void {
    if (this.form.invalid || this.imageMsg()) {
      this.form.markAllAsTouched();
      return;
    }
    this.sending.set(true);
    this.error.set(null);
    const { title, text } = this.form.getRawValue();
    this.comments.create(this.locationId(), { title: title.trim(), text: text.trim() }, this.image()).subscribe({
      next: (c) => {
        this.items.update((list) => [c, ...list]);
        this.form.reset();
        this.image.set(null);
        fileInput.value = '';
        this.sending.set(false);
      },
      error: (err) => {
        this.error.set(err?.error?.error ?? 'Slanje komentara nije uspelo.');
        this.sending.set(false);
      },
    });
  }

  protected remove(c: Comment): void {
    if (!confirm(`Obrisati komentar „${c.title}“?`)) return;
    this.comments.delete(c.id).subscribe({
      next: () => this.items.update((list) => list.filter((x) => x.id !== c.id)),
      error: (err) => this.error.set(err?.error?.error ?? 'Brisanje nije uspelo.'),
    });
  }
}
