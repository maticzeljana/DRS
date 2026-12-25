export interface PopularLocation {
  id: number;
  name: string;
  water_type: string;
  image_url: string | null;
  author_id: number;
  author_name: string;
  average_rating: number | null;
  ratings_count: number;
  favorites_count: number;
}

export interface TopAuthor {
  author_id: number;
  first_name: string;
  last_name: string;
  average_rating: number;
  rated_locations: number;
}
