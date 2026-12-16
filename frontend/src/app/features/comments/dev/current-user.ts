// STUB(Željana): privremeno čita id ulogovanog korisnika iz JWT tokena u localStorage.
// Kada Željanin AuthService bude spojen, zameniti pozivom njenog servisa
// (trenutni korisnik) i obrisati ovaj fajl.
export function currentUserId(): number | null {
  const token = localStorage.getItem('token');
  if (!token) return null;
  try {
    const payload = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')));
    return payload.sub ? Number(payload.sub) : null;
  } catch {
    return null;
  }
}
