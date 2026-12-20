export type UserRole = 'angler' | 'author' | 'admin';

export const ROLE_LABELS: Record<UserRole, string> = {
  angler: 'Ribolovac',
  author: 'Autor',
  admin: 'Administrator',
};
export type Gender = 'male' | 'female' | 'other';

export interface User {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
  birth_date: string;
  gender: Gender;
  country: string;
  street: string;
  street_number: string;
  role: UserRole;
  image_url: string | null;
  created_at: string;
}

export const GENDER_OPTIONS: { value: Gender; label: string }[] = [
  { value: 'male', label: 'Muški' },
  { value: 'female', label: 'Ženski' },
  { value: 'other', label: 'Drugo' },
];

export interface UpdateProfileRequest {
  first_name: string;
  last_name: string;
  email: string;
  birth_date: string;
  gender: Gender;
  country: string;
  street: string;
  street_number: string;
}
