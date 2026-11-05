"""R69.17 to R69.18: select latest retained record IDs, independent of source order."""
from pathlib import Path
def script(source):
 assert source.count("const PHOENIX_UI_VERSION='R69.17';")==1 and 'function orderedWorkRecords(' not in source
 source=source.replace("const PHOENIX_UI_VERSION='R69.17';","const PHOENIX_UI_VERSION='R69.18';",1)
 anchor='function recordsWithoutUpdates(){';assert source.count(anchor)==1;source=source.replace(anchor,(Path(__file__).parent/'record_order.js').read_text()+'\n'+anchor,1)
 old='prose(String(state.cache.improvements.document).split(/\\n(?=## )/).slice(0,3).join("\\n"))';assert source.count(old)==1;source=source.replace(old,'prose(latestWorkSummary(state.cache.improvements.document))',1)
 old='all=parts.filter(p=>/^#{2,3} E\\d+/.test(p)).reverse().filter';assert source.count(old)==1;source=source.replace(old,'all=orderedWorkRecords(doc).filter',1);return source

def index(source):
 assert source.count('>Version R69.17</button>')==1 and source.count('Phoenix Version R69.17</h2>')==1
 source=source.replace('>Version R69.17</button>','>Version R69.18</button>').replace('Phoenix Version R69.17</h2>','Phoenix Version R69.18</h2>')
 old='command.js?v=trust-readiness-R69.17';assert source.count(old)==1;source=source.replace(old,'command.js?v=records-order-R69.18',1)
 marker='<h3>R69.17';assert source.count(marker)==1
 return source.replace(marker,'<h3>R69.18 — Current work records</h3><p>Enterprise work and Security Improvements select newest retained record IDs independently of document order; search, pagination and history remain.</p>'+marker,1)
