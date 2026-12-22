/**
 * prayerCard.js — Renders a single ESV verse + reflection + prayer card.
 */

export function createPrayerCard(item) {
  const card = document.createElement('div');
  card.className = 'prayer-card';

  const label = document.createElement('div');
  label.className = 'card-label';
  label.textContent = 'Intercessory Prayer';
  card.appendChild(label);

  // esv_verse = verse text, esv_ref = "Book Chapter:Verse" (separate fields)
  if (item.esv_verse) {
    const verse = document.createElement('blockquote');
    verse.className = 'verse';
    verse.textContent = item.esv_verse;
    card.appendChild(verse);

    if (item.esv_ref) {
      const ref = document.createElement('cite');
      ref.className = 'verse-ref';
      ref.textContent = `— ${item.esv_ref}`;
      card.appendChild(ref);
    }
  }

  if (item.reflection) {
    const reflection = document.createElement('p');
    reflection.className = 'reflection';
    reflection.textContent = item.reflection;
    card.appendChild(reflection);
  }

  const prayer = document.createElement('p');
  prayer.className = 'prayer-text';
  prayer.textContent = item.prayer || '';
  card.appendChild(prayer);

  if (item.amen) {
    const amen = document.createElement('p');
    amen.className = 'prayer-amen';
    amen.textContent = item.amen;
    card.appendChild(amen);
  }

  return card;
}
