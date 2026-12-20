import { Gender, User } from './user.model';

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
  retry_after?: number;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: 'Bearer';
  user: User;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}
