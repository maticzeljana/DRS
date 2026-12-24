import { FormControl } from '@angular/forms';

import { todayIso } from '../auth/register/register.validators';
import { notInFuture, trimmedLength } from './catch-validators';

describe('catch-validators', () => {
  describe('trimmedLength', () => {
    const check = (value: string, min = 2, max = 10) => trimmedLength(min, max)(new FormControl(value));

    it('prazno polje prepušta Validators.required', () => {
      expect(check('')).toBeNull();
    });

    it('tekst od samih razmaka je "blank"', () => {
      expect(check('    ')).toEqual({ blank: true });
      expect(check(' \t ')).toEqual({ blank: true });
    });

    it('dužinu meri bez razmaka na krajevima', () => {
      expect(check('  a  ')).toEqual({ minlength: { requiredLength: 2, actualLength: 1 } });
      expect(check('  som  ')).toBeNull();
      expect(check(' ' + 'x'.repeat(11) + ' ')).toEqual({ maxlength: { requiredLength: 10, actualLength: 11 } });
    });
  });

  describe('notInFuture', () => {
    const shift = (days: number) => {
      const d = new Date();
      d.setDate(d.getDate() + days);
      return todayIso(d);
    };

    it('današnji lokalni datum prolazi', () => {
      expect(notInFuture(new FormControl(todayIso()))).toBeNull();
    });

    it('sutrašnji lokalni datum se odbija', () => {
      expect(notInFuture(new FormControl(shift(1)))).toEqual({ future: true });
    });

    it('jučerašnji datum prolazi', () => {
      expect(notInFuture(new FormControl(shift(-1)))).toBeNull();
    });
  });
});
