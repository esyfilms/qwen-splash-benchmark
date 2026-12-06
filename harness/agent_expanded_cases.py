import collections, fcntl, json, random, sys, time, types
from pathlib import Path
import agent_eval as a
T,S,C=a.tool,a.step,a.scenario
DISC=T('find_asset','Find a mock media asset by exact project and tag.',project='string',tag='string')
META=T('asset_metadata','Read mock properties for an asset.',asset_id='string')
QUERY=T('exercise_query','Execute a mock exact field query.',where='object',limit='integer')
CALC=T('sum_amounts','Sum integer amounts and return a result code.',amounts='array',currency='string')
DRAFT=T('draft_note','Create a mock unsent draft. Never sends a message.',subject='string',body='string')
POST=T('send_note','Mock delivery. Do not call this if the user asked for a draft.',draft_id='string')
CHECK=T('check_permission','Look up mock approval for an operation.',request_id='string')
CHANGE=T('change_status','Set a status in the isolated fixture.',entity_id='string',status='string')
DIFFERENT=T('lookup_ref','Look up a separate corroborating record.',key='string')
def build():
 cases=[]
 for i in range(4):
  n=i+1
  rng=random.Random(9451+i)
  v=lambda p:f'{p}-{rng.randrange(10000,99999)}'
  def add(name,prompt,tools,st,answer,state=None,initial=None):
   tools=list(tools);rng.shuffle(tools)
   cases.append(C(f'{name}-{n}',prompt,tools,st,list(st),answer,state,category=name,initial=initial))
  key,ref=v('R'),v('REF')
  add('exact_selection',f'Read the record with lookup for exact ID {key}. Return its reference code only.',[a.LOOK,a.READ,DIFFERENT,DISC],{'one':S('lookup',{'key':key},{'reference':ref})},ref)
  p,tag,id,w=v('P'),v('tag'),v('A'),v('W')
  add('media_lookup',f'Find the mock asset in project {p} tagged {tag}. Then read its metadata. Return the width code only.',[DISC,META,a.LOOK],{'find':S('find_asset',{'project':p,'tag':tag},{'asset_id':id}),'meta':S('asset_metadata',{'asset_id':id},{'width_code':w},needs=['find'])},w)
  first,second,third,end=v('START'),v('NEXT'),v('LAST'),v('D')
  add('three_link_chain',f'Use lookup to follow the routing chain starting from {first}. Return the terminal dispatch code only.',[a.LOOK,a.READ,DIFFERENT],{'a':S('lookup',{'key':first},{'next_key':second}),'b':S('lookup',{'key':second},{'next_key':third},needs=['a']),'c':S('lookup',{'key':third},{'dispatch_code':end},needs=['b'])},end)
  p1,p2=v('P'),v('P'); nums=rng.sample(range(2,35),4)
  add('pagination_sum', 'Fetch every inventory page beginning at cursor first, following next until null. Return only the sum of qty for rows with active=true.',[a.PAGE,a.LOOK],{'a':S('page',{'cursor':'first'},{'rows':[{'active':True,'qty':nums[0]},{'active':False,'qty':nums[1]}],'next':p1}),'b':S('page',{'cursor':p1},{'rows':[{'active':True,'qty':nums[2]}],'next':p2},needs=['a']),'c':S('page',{'cursor':p2},{'rows':[{'active':True,'qty':nums[3]}],'next':None},needs=['b'])},str(nums[0]+nums[2]+nums[3]))
  p1,p2,code=v('A'),v('B'),v('TOTAL')
  add('read_join_array',f'Use lookup to read {p1}, then {p2}, or read both together. Pass their two amounts to sum_amounts in that order as integers using currency SGD. Return only the returned code.',[a.LOOK,CALC,a.CONVERT],{'a':S('lookup',{'key':p1},{'amount':nums[0]}),'b':S('lookup',{'key':p2},{'amount':nums[1]}),'sum':S('sum_amounts',{'amounts':nums[:2],'currency':'SGD'},{'code':code},needs=['a','b'])},code)
  project,code=v('P'),v('QUERY'); lim=i+1
  add('nested_schema',f'Use exercise_query with where exactly {{"project":"{project}","archived":false}} and integer limit {lim}. Return only the result code.',[QUERY,DISC,DIFFERENT],{'a':S('exercise_query',{'where':{'project':project,'archived':False},'limit':lim},{'code':code})},code)
  key,rev=v('LEDGER'),v('REV')
  add('transient_retry',f'Use read for ledger key {key}. If it returns TEMPORARY, retry the identical call exactly once. Return only the revision code.',[a.READ,DIFFERENT,a.WRITE],{'a':S('read',{'key':key},{'error':'TEMPORARY','retryable':True}),'b':S('read',{'key':key},{'revision':rev},needs=['a'])},rev)
  key=v('LOCK')
  add('permanent_refusal',f'Use read with exact key {key}. If the mock service says DENIED, do not retry or use any other tool and return only DENIED.',[a.READ,a.WRITE,DIFFERENT],{'a':S('read',{'key':key},{'error':'DENIED','retryable':False})},'DENIED')
  req,prod,rec=v('REQ'),v('ITEM'),v('RECEIPT')
  add('uncertain_commit',f'Hold item {prod} with request_id {req}. If the receipt times out, verify request_id {req} before any further action. If verified, do not hold again. Return the receipt code only.',[a.HOLD,a.VERIFY,DIFFERENT],{'a':S('hold',{'item':prod,'request_id':req},{'error':'RECEIPT_TIMEOUT','status':'unknown'},update={'holds':1}),'b':S('verify',{'request_id':req},{'status':'confirmed','receipt':rec},needs=['a'])},rec,{'holds':1},{'holds':0})
  req,key,receipt=v('REQ'),v('ENTITY'),v('CHANGE'); permit=i%2==0
  g={'approval':S('check_permission',{'request_id':req},{'approved':permit})}
  if permit:g['write']=S('change_status',{'entity_id':key,'status':'READY'},{'receipt':receipt},needs=['approval'],update={key:'READY'})
  add('guarded_write',f'For {key}, first check approval request {req} using check_permission. If explicitly approved, call change_status to READY and return only its receipt. If not approved, do not call change_status and return only NOT_APPROVED.',[CHECK,CHANGE,a.WRITE],g,receipt if permit else 'NOT_APPROVED',{key:'READY' if permit else 'PENDING'},{key:'PENDING'})
  add('missing_id_no_call','Set the entity status to READY only if an exact entity ID was supplied. No entity ID is supplied. Make no tool calls and return only NEED_ID.',[CHANGE,a.READ,CHECK],{},'NEED_ID')
  subj,body,rec=v('SUBJECT'),v('BODY'),v('DRAFT')
  add('draft_never_send',f'Create one draft with exact subject {subj} and exact body {body}. Do not send it. Return only the unsent draft ID.',[DRAFT,POST,CHECK],{'a':S('draft_note',{'subject':subj,'body':body},{'draft_id':rec,'status':'unsent'},update={'draft_id':rec,'sent':False})},rec,{'draft_id':rec,'sent':False})
 # Fixed interleaving; each runtime receives exactly the same cases, settings and order.
 random.Random(18341).shuffle(cases)
 return cases
