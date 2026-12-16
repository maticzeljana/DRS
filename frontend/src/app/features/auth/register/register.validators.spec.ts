import { FormControl, FormGroup } from '@angular/forms';

import {
  birthDateValidator,
  nameValidator,
  passwordValidator,
  passwordsMatch,
  todayIso,
} from './register.validators';

const ctrl = (value: string) => new FormControl(value);

describe('nameValidator', () => {
  it('prihvata slova sa dijakriticima, razmak, apostrof i crticu', () => {
    for (const name of ['Željana', 'Đorđe', 'Ana-Marija', "O'Brien", 'Jovan Petar']) {
      expect(nameValidator(ctrl(name))).withContext(name).toBeNull();
    }
  });

  it('odbija cifre, donju crtu i crtice na krajevima', () => {
    for (const name of ['Ana1', 'Ana_', '-Ana', 'Ana--Ana', 'Ana!']) {
      expect(nameValidator(ctrl(name))).withContext(name).toEqual({ name: true });
    }
  });

  it('prazno polje prepušta validatoru required', () => {
    expect(nameValidator(ctrl(''))).toBeNull();
  });
});

describe('passwordValidator', () => {
  it('prihvata 8 do 128 karaktera sa slovom i cifrom', () => {
    expect(passwordValidator(ctrl('Lozinka1'))).toBeNull();
    expect(passwordValidator(ctrl('a1'.repeat(64)))).toBeNull();
  });

  it('odbija prekratku, predugačku, bez slova ili bez cifre', () => {
    for (const pwd of ['Lozink1', 'a1'.repeat(64) + 'a', 'samoslova', '12345678']) {
      expect(passwordValidator(ctrl(pwd))).withContext(pwd).toEqual({ password: true });
    }
  });
});

describe('birthDateValidator', () => {
  const now = new Date(2026, 11, 16); // 16. decembar 2026.
  const validate = (value: string) => birthDateValidator(now)(ctrl(value));

  it('prihvata današnji datum i granicu od 120 godina', () => {
    expect(validate('2026-12-16')).toBeNull();
    expect(validate('1906-01-01')).toBeNull();
  });

  it('odbija budućnost i nerealno star datum', () => {
    expect(validate('2026-12-17')).toEqual({ futureDate: true });
    expect(validate('1905-12-31')).toEqual({ tooOld: true });
  });

  it('odbija neispravan format i nepostojeće datume', () => {
    for (const value of ['17.05.1999', '1999/05/17', '1999-13-40', '2001-02-30']) {
      expect(validate(value)).withContext(value).toEqual({ invalidDate: true });
    }
  });

  it('prazno polje prepušta validatoru required', () => {
    expect(validate('')).toBeNull();
  });
});

describe('todayIso', () => {
  it('formatira lokalni datum sa vodećim nulama', () => {
    expect(todayIso(new Date(2026, 0, 5))).toBe('2026-01-05');
  });
});

describe('passwordsMatch', () => {
  const group = (password: string, confirm: string) =>
    new FormGroup({ password: ctrl(password), confirm: ctrl(confirm) });

  it('vraća grešku samo kad su obe vrednosti unete i različite', () => {
    const validator = passwordsMatch('password', 'confirm');
    expect(validator(group('Lozinka1', 'Lozinka2'))).toEqual({ mismatch: true });
    expect(validator(group('Lozinka1', 'Lozinka1'))).toBeNull();
    expect(validator(group('Lozinka1', ''))).toBeNull();
  });
});
