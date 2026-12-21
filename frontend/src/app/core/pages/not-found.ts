import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-not-found',
  imports: [RouterLink],
  template: `
    <section class="page narrow">
      <div class="card state-page">
        <p class="eyebrow">Greška 404</p>
        <h1>Stranica nije pronađena</h1>
        <p>Adresa koju tražite ne postoji.</p>
        <a class="btn secondary" routerLink="/locations">Nazad na lokacije</a>
      </div>
    </section>
  `,
})
export class NotFound {}
