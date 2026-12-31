import { AbstractControl, ValidationErrors } from '@angular/forms';

import { todayIso } from '../auth/register/register.validators';
import { apiErrorMessage } from '../../shared/api-error';
import { imageError } from '../../shared/image-validation';
import { trimmedLength } from '../../shared/text-validation';

export { apiErrorMessage, imageError, trimmedLength };

/** Datum ulova ne sme biti u budućnosti. "Danas" se računa po LOKALNOM vremenu
 *  (todayIso), a ne po UTC-u, pa se današnji datum ne odbija oko ponoći. */
export function notInFuture(control: AbstractControl<string | null>): ValidationErrors | null {
  if (!control.value) return null;
  return control.value > todayIso() ? { future: true } : null;
}
