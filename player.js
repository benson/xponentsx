const find = selector => document.querySelector(selector);
const audio = find('audio');
const slider = find('input');
const play = find('.play');
let index = 0;
let pending = null;

function stamp(seconds) {
  const n = Math.floor(seconds);
  return [Math.floor(n / 60), n % 60].map(x => String(x).padStart(2,'0')).join(':');
}

function updateTime() {
  const duration = Number.isFinite(audio.duration) ? audio.duration : tracks[index].duration;
  slider.max = duration;
  slider.value = pending ?? audio.currentTime;
  slider.setAttribute('aria-valuetext', stamp(slider.value));
  find('#time').textContent = stamp(slider.value) + ' / ' + stamp(Math.round(duration));
}

function sync() {
  const playing = !audio.paused;
  play.classList.toggle('pause', playing);
  play.setAttribute('aria-label', playing ? 'Pause' : 'Play');
  rows.forEach((li,i) => {
    li.classList.toggle('current', i === index);
    const active = playing && i === index;
    const button = li.querySelector('.small');
    button.classList.toggle('pause', active);
    button.setAttribute('aria-label', (active ? 'Pause ' : 'Play ') + tracks[i].name);
  });
  updateTime();
}

function start() {
  audio.play().catch(error => {
    if (error.name !== 'AbortError') find('#time').textContent = 'Playback unavailable';
  });
}

function select(i, autoplay = true) {
  index = i;
  pending = null;
  const track = tracks[i];
  find('#now').textContent = track.name;
  audio.src = 'audio/' + track.file + '.mp3';
  if ('mediaSession' in navigator && 'MediaMetadata' in window) {
    navigator.mediaSession.metadata = new MediaMetadata({
      title: track.name, artist: 'xPONENTSx', album: 'Carry the One',
      artwork: [{src:'art/cover.webp',type:'image/webp'}]
    });
  }
  sync();
  if (autoplay) start();
}
function toggle() {
  if (audio.paused) start();
  else audio.pause();
}
function previous() {
  if (index === 0 || audio.currentTime > 3) audio.currentTime = 0;
  else select(index - 1);
}
function next() {
  select((index + 1) % tracks.length);
}

const rows = tracks.map((track,i) => {
  const li = document.createElement('li');
  li.innerHTML = `<div class="row">
    <button class="small"></button>
    <button class="song"><span>${i+1}.</span>${track.name}</button>
    <span class="duration">${stamp(Math.round(track.duration))}</span>
    <button class="lyric" aria-expanded="false" aria-controls="verse${i}">lyrics</button>
    </div><div hidden class="verse" id="verse${i}"></div>`;
  const verse = li.querySelector('.verse');
  verse.textContent = track.lyrics;
  li.querySelector('.lyric').onclick = event => {
    verse.hidden = !verse.hidden;
    event.currentTarget.setAttribute('aria-expanded', String(!verse.hidden));
    event.currentTarget.textContent = verse.hidden ? 'lyrics' : 'hide lyrics';
  };
  li.querySelector('.small').onclick = li.querySelector('.song').onclick =
    () => i === index ? toggle() : select(i);
  find('ol').append(li);
  return li;
});

find('#runtime').textContent = 'Streaming · 5 tracks · ' +
  stamp(Math.round(tracks.reduce((sum,t) => sum + t.duration, 0)));
play.onclick = toggle;
find('.next').onclick = next;
find('.prev').onclick = previous;
slider.oninput = () => {
  if (audio.readyState) audio.currentTime = Number(slider.value);
  else pending = Number(slider.value);
  updateTime();
};
audio.onloadedmetadata = () => {
  if (pending !== null) audio.currentTime = pending;
  pending = null;
  updateTime();
};
audio.ontimeupdate = updateTime;
audio.onplay = audio.onpause = sync;
audio.onended = () => index < tracks.length - 1 ? next() : select(0,false);
if ('mediaSession' in navigator) {
  navigator.mediaSession.setActionHandler('nexttrack',next);
  navigator.mediaSession.setActionHandler('previoustrack',previous);
}
select(0,false);

const dialog = find('dialog');
document.querySelectorAll('[data-view]').forEach(link => {
  link.onclick = event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const img = dialog.querySelector('img');
    img.alt = link.querySelector('img')?.alt || link.textContent;
    img.src = link.href;
    dialog.showModal();
  };
});
dialog.onclick = () => dialog.close();
function navigation() {
  const selected = location.hash === '#merch' ? '#merch' : '#music';
  document.querySelectorAll('nav a').forEach(link => {
    if (link.hash === selected) link.setAttribute('aria-current','location');
    else link.removeAttribute('aria-current');
  });
}
window.onhashchange = navigation;
navigation();
