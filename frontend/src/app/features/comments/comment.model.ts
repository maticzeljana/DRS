/** Komentar kako ga vraća backend (CommentOutSchema). */
export interface Comment {
  id: number;
  user_id: number;
  author_name: string;
  location_id: number;
  title: string;
  text: string;
  image_url: string | null;
  created_at: string;
}

/** Šta šaljemo pri ostavljanju komentara (CommentInSchema). */
export interface CommentInput {
  title: string;
  text: string;
}
