/**
 * newsCard.js — Renders a single news headline card.
 */

export function createNewsCard(item) {
    const card = document.createElement('div');
    card.className = 'news-card';

    const label = document.createElement('div');
    label.className = 'card-label';
    label.textContent = 'News';
    card.appendChild(label);

    const heading = document.createElement('h2');
    const safeLink = getSafeHttpUrl(item.link);
    if (safeLink) {
        const anchor = document.createElement('a');
        anchor.href = safeLink;
        anchor.target = '_blank';
        anchor.rel = 'noopener noreferrer';
        anchor.textContent = item.title || '';
        heading.appendChild(anchor);
    } else {
        heading.textContent = item.title || '';
    }
    card.appendChild(heading);

    const meta = document.createElement('div');
    meta.className = 'news-meta';

    const source = document.createElement('span');
    source.className = 'source';
    source.textContent = item.source || 'Google News';
    meta.appendChild(source);

    if (item.published) {
        const sep = document.createElement('span');
        sep.className = 'sep';
        meta.appendChild(sep);

        const published = document.createElement('span');
        published.textContent = formatDate(item.published);
        meta.appendChild(published);
    }

    card.appendChild(meta);

    return card;
}

function getSafeHttpUrl(rawUrl) {
    if (!rawUrl || typeof rawUrl !== 'string') return null;
    try {
        const parsed = new URL(rawUrl);
        if (parsed.protocol === 'https:' || parsed.protocol === 'http:') {
            return parsed.href;
        }
    } catch {
        return null;
    }
    return null;
}

function formatDate(raw) {
    try {
        const d = new Date(raw);
        return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
    } catch {
        return raw;
    }
}
