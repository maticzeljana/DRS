import { apiErrorMessage } from './location-utils';

describe('apiErrorMessage za lokacije', () => {
  it('prikazuje naziv polja na srpskom', () => {
    const err = { error: { error: 'Neispravni podaci.', details: { name: ['Polje je obavezno.'] } } };
    expect(apiErrorMessage(err, 'x')).toBe('Neispravni podaci. Naziv: Polje je obavezno.');
  });

  it('ispisuje poruke za stavke liste', () => {
    const err = { error: { details: { target_fish: { 0: ['Dozvoljeno je 2 do 80 karaktera.'] } } } };
    expect(apiErrorMessage(err, 'x')).toContain('Ciljna riba: Dozvoljeno je 2 do 80 karaktera.');
  });
});
