/** Ulov kako ga vraća backend (CatchOutSchema). */
export interface Catch {
  id: number;
  user_id: number;
  location_id: number;
  species: string;
  weight_kg: number;
  length_cm: number;
  caught_on: string; // 'YYYY-MM-DD'
  image_url: string | null;
  created_at: string;
}

/** Šta šaljemo pri unosu i izmeni (CatchInSchema). */
export interface CatchInput {
  species: string;
  weight_kg: number;
  length_cm: number;
  caught_on: string;
}

/** Odgovor GET /locations/{id}/catches */
export interface LocationCatches {
  items: Catch[];
  record: Catch | null;
}
