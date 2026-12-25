import { Location } from '../locations/location.model';

export interface BiggestCatch {
  species: string;
  weight_kg: number;
  length_cm: number;
  caught_on: string;
  image_url: string | null;
  location_id: number;
  location_name: string;
  angler_name: string;
}

export interface AuthorProfileData {
  id: number;
  first_name: string;
  last_name: string;
  country: string;
  image_url: string | null;
  joined_at: string;
  locations_count: number;
  average_rating: number | null;
  biggest_catch: BiggestCatch | null;
  locations: Location[];
}
