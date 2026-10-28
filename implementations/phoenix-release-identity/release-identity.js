const PHOENIX_UI_VERSION='R69.3';
function phoenixReleaseLine(snapshot){
 let text='<p class="count">Phoenix Version '+esc(PHOENIX_UI_VERSION);
 if(snapshot&&typeof snapshot.version==='string'){
  if(typeof snapshot.git_tag==='string'&&snapshot.git_tag)text+=' · <a href="https://github.com/daemon-architect/project-daemon/releases/tag/'+encodeURIComponent(snapshot.git_tag)+'" target="_blank" rel="noopener noreferrer">Source snapshot '+esc(snapshot.version)+' ↗</a>';
  else text+=' · Source snapshot '+esc(snapshot.version);
  if(Number.isInteger(snapshot.file_count)&&snapshot.file_count>=0)text+=' · '+snapshot.file_count+' files in that snapshot';
 }
 return text+'</p>';
}
