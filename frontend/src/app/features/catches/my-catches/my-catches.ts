import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { Catch } from '../catch.model';
import { CatchService } from '../catch.service';
import { apiErrorMessage } from '../catch-validators';

/** Stranica /catches/mine: moji zapisi, izmena i brisanje. */
@Component({
  selector: 'app-my-catches',
  imports: [RouterLink, DatePipe, DecimalPipe],
  templateUrl: './my-catches.html',
  styleUrl: '../catches.css',
})
export class MyCatches implements OnInit {
  private readonly catches = inject(CatchService);

  protected readonly items = signal<Catch[]>([]);
  protected readonly loading = signal(true);
  protected readonly error = signal<string | null>(null);
  /** true ako sama lista nije učitana; tada ne prikazujemo tabelu ni „nemaš ulova“. */
  protected readonly loadFailed = signal(false);

  ngOnInit(): void {
    this.catches.mine().subscribe({
      next: (list) => {
        this.items.set(list);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(apiErrorMessage(err, 'Učitavanje nije uspelo.'));
        this.loadFailed.set(true);
        this.loading.set(false);
      },
    });
  }

  protected remove(c: Catch): void {
    if (!confirm(`Obrisati ulov „${c.species}“ od ${c.weight_kg} kg?`)) return;
    this.catches.delete(c.id).subscribe({
      next: () => this.items.update((list) => list.filter((x) => x.id !== c.id)),
      error: (err) => this.error.set(apiErrorMessage(err, 'Brisanje nije uspelo.')),
    });
  }
}
