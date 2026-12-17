import { HttpContextToken } from '@angular/common/http';

/**
 * Zahtevi označeni ovim tokenom ne pokreću automatsku odjavu i preusmeravanje
 * na prijavu kad server odgovori sa 401 (koristi ga AuthService.restoreSession).
 */
export const SKIP_UNAUTHORIZED_HANDLING = new HttpContextToken<boolean>(() => false);
