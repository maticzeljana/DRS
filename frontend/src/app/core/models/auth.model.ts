import { Gender } from './user.model';

export interface RegisterRequest {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
  birth_date: string;
  gender: Gender;
  country: string;
  street: string;
  street_number: string;
}

export interface ApiErrorBody {
  error: string;
  details?: Record<string, string[]>;
}
