"""Read-only scan of all locally fetched Git objects, including DOCX XML.
AUDIT_PRIVATE_TERMS accepts a JSON string list. Keep terms and results local.
Fetch remote branches/tags first. This scan cannot verify deleted remote objects.
"""
import subprocess,json,re,io,zipfile,collections
from pathlib import Path
from lxml import etree
out=Path('tmp/privacy-audit'); out.mkdir(parents=True,exist_ok=True)
def git(*a):return subprocess.check_output(['git',*a])
patterns={
'project_terms': '|'.join(re.escape(t) for t in json.loads(__import__('os').environ.get('AUDIT_PRIVATE_TERMS','[]'))) or r'(?!)',
'local_path':r'(?<![A-Za-z])[A-Za-z]:[\\/][^\r\n<>"\x00]{2,150}|/Users/[^\s]+',
'secret':r'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16}',
'contact':r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
}
objects={}
for line in git('rev-list','--objects','--all').decode('utf8').splitlines():
 oid,_,name=line.partition(' ')
 if name and git('cat-file','-t',oid).strip()==b'blob':objects[oid]=name
findings=[];meta=[]
for oid,name in objects.items():
 data=git('cat-file','blob',oid)
 parts={name:data}
 if zipfile.is_zipfile(io.BytesIO(data)):
  z=zipfile.ZipFile(io.BytesIO(data));parts={name+'!'+n:z.read(n) for n in z.namelist() if n.endswith(('.xml','.rels','.txt','.json'))}
  for n in ['docProps/core.xml','docProps/app.xml']:
   if n in z.namelist():
    r=etree.fromstring(z.read(n));vals={etree.QName(e).localname:e.text for e in r if e.text}
    meta.append(dict(oid=oid,path=name,part=n,values=vals))
 for part,raw in parts.items():
  s=raw.decode('utf8',errors='replace')
  for kind,pat in patterns.items():
   matches=list(dict.fromkeys(re.findall(pat,s,re.I)))
   if matches:findings.append(dict(oid=oid,path=part,kind=kind,matches=matches))
commits=git('log','--all','--format=%H%x09%an%x09%ae%x09%s').decode('utf8')
(out/'history-findings.json').write_text(json.dumps(findings,ensure_ascii=False,indent=2),'utf8')
(out/'metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),'utf8')
(out/'commits.txt').write_text(commits,'utf8')
print('Blobs',len(objects),'commits',len(commits.splitlines()),'findings',len(findings),'docx versions',len(meta)//2)
for kind in patterns:
 names=sorted({v['path'].split('!')[0] for v in findings if v['kind']==kind})
 print(kind,len(names),names[:20])
for v in meta:
 if v['part'].endswith('core.xml'):print(v['path'], 'author metadata recorded locally')
