import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-forbidden',
  imports: [RouterLink],
  template: `
    <section class="page narrow" role="alert">
      <div class="card state-page">
        <p class="eyebrow">Greška 403</p>
        <h1>Nemate pristup</h1>
        <p>Ova stranica nije dostupna za vašu ulogu.</p>
        <a class="btn secondary" routerLink="/locations">Nazad na lokacije</a>
      </div>
    </section>
  `,
})
export class Forbidden {}
