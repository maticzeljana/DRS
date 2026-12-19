import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-forbidden',
  imports: [RouterLink],
  template: `
    <section class="notice" role="alert">
      <h1>Nemate pristup</h1>
      <p>Ova stranica nije dostupna za vašu ulogu.</p>
      <a routerLink="/locations">Nazad na lokacije</a>
    </section>
  `,
  styleUrl: './notice.css',
})
export class Forbidden {}
