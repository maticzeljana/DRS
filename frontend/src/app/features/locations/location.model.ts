
export interface Location {
  id: number;
  author_id: number;
  author_name: string;
  name: string;
  latitude: number;
  longitude: number;
  water_type: string;
  target_fish: string[];
  season: string;
  time_of_day: string;
  duration: string;
  difficulty: Difficulty;
  anglers_count: number;
  equipment: string;
  technique: string;
  image_url: string | null;
  tags: string[];
  average_rating: number | null;
  ratings_count: number;
  favorites_count: number;
  my_rating: number | null;
  is_favorite: boolean;
}

export interface LocationInput {
  name: string;
  latitude: number;
  longitude: number;
  water_type: string;
  target_fish: string[];
  season: string;
  time_of_day: string;
  duration: string;
  difficulty: Difficulty;
  anglers_count: number;
  equipment: string;
  technique: string;
  tags: string[];
}

export type Difficulty = 'beginner' | 'intermediate' | 'advanced';


export const DIFFICULTY_LABELS: Record<Difficulty, string> = {
  beginner: 'Početnik',
  intermediate: 'Srednji',
  advanced: 'Napredni',
};


export const ALLOWED_TAGS = ['noćni ribolov', 'besplatno', 'pogodno za decu', 'potrebna dozvola'];


export const WATER_TYPE_SUGGESTIONS = ['reka', 'jezero', 'kanal', 'more', 'šljunčara'];