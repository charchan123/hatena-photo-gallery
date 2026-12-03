import {readFile, writeFile} from 'node:fs/promises';

export function buildDataset(entries, mode) {
  if (!['internal', 'reader', 'fixture'].includes(mode)) throw Error('Unknown preview mode');
  return {
    mode,
    entries: entries.map(({publicProfile, internalProfile, notes}) => {
      const profile = mode === 'internal' ? internalProfile : publicProfile;
      const displayed = notes.filter(n => {
        if (n.status !== 'candidate') return false;
        if (mode === 'internal') return n.approval === 'human_review_pending' || n.approval === 'approved';
        if (mode === 'fixture') return n.fixture === true && n.approval === 'simulated_approved';
        return n.fixture !== true && n.approval === 'approved' && n.approvedRevision === n.revision &&
          /^[a-f0-9]{64}$/u.test(n.revision ?? '') &&
          n.appliesToRevision === publicProfile.revision && /^[a-f0-9]{64}$/u.test(publicProfile.revision ?? '');
      });
      return {...profile, notes: displayed.map(({heading, body, scope, research, location, sources}) =>
        ({heading, body, scope, research, location, sources}))};
    })
  };
}

export async function render(entries, mode) {
  const read = name => readFile(new URL(name, import.meta.url), 'utf8');
  const [template, css, app] = await Promise.all(['template.html', 'style.css', 'app.js'].map(read));
  const data = JSON.stringify(buildDataset(entries, mode)).replaceAll('<', '\\u003c');
  const replacements = { STYLE: css, APP: app, DATA: data };
  return template.replace(/\/\*__(STYLE|APP|DATA)__\*\//gu, (_, key) => replacements[key]);
}

if (process.argv[2]) {
  const [, , file, mode, destination] = process.argv;
  const entries = JSON.parse(await readFile(file, 'utf8'));
  await writeFile(destination, await render(entries, mode));
}
