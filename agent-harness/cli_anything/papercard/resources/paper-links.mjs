export function paperUrl(id, version) {
  const revision = version.split(' · ')[0].trim();
  return 'https://arxiv.org/html/' + id + (/^v\d+$/.test(revision) ? revision : '');
}

// A blob URL opens in the browser's image viewer without a network or sibling file.
// The caller owns the URL and revokes it when the figure leaves the page.
export function figureUrl(image) {
  const prefix = 'data:image/png;base64,';
  if (!image.startsWith(prefix)) throw new Error('Expected an embedded PNG');
  const raw = atob(image.slice(prefix.length));
  const bytes = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
  return URL.createObjectURL(new Blob([bytes], {type: 'image/png'}));
}
