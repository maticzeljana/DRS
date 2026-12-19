import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-not-found',
  imports: [RouterLink],
  template: `
    <section class="notice">
      <h1>Stranica nije pronađena</h1>
      <p>Adresa koju tražite ne postoji.</p>
      <a routerLink="/locations">Nazad na lokacije</a>
    </section>
  `,
  styleUrl: './notice.css',
})
export class NotFound {}
