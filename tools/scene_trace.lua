-- Host for selected pinned AVG methods. Engine writes become timestamped requests.
local function noop() end
local function identity(_,id) return id end
local function vec(x,y,z) return {x=x,y=y,z=z} end
local function tween()
  return {SetEase=function(self) return self end, SetUpdate=function(self) return self end}
end
local function node() return {SetActive=noop,SetTrigger=noop,Play=noop} end
local function fallback(t,k) return k end
Ease=setmetatable({},{__index=fallback})
EventId=setmetatable({},{__index=fallback})
Vector2=vec
Vector3=setmetatable({zero=vec(0,0,0),one=vec(1,1,1)},{__call=function(_,...) return vec(...) end})
Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
AdjustMainRoleAvgCharId=function(id) return id end
dotween_callback_handler=function(_,f) return f end
printLog=noop
printError=error
local now,ev,tasks,actors,stages,changes,voices=0,nil,{},{},{},{},{}
local function micro(s) return math.floor(s*1000000+0.5) end
local function after(seconds,cb)
  local timer={due=now+micro(seconds),callback=cb,SetSpeed=noop,Cancel=function(self) self.cancelled=true end}
  table.insert(tasks,timer)
  return timer
end
local function advance(t)
  while true do
    local nextIndex
    for i,task in ipairs(tasks) do
      if task.due<=t and (not nextIndex or task.due<tasks[nextIndex].due) then nextIndex=i end
    end
    if not nextIndex then break end
    local task=table.remove(tasks,nextIndex)
    now=task.due
    if not task.cancelled then task.callback() end
  end
  now=t
end
local function request(target,prop,value,duration,ease)
  local old=target[prop]
  local item={row=ev.row,property=prop,value=value,at=now,finish=now+micro(duration or 0),ease=ease}
  if old then
    item.previousTarget=old.value
    if old.finish>now then item.overlap=old.row end
  end
  target[prop]=item
  table.insert(changes,item)
end
local function stage(i)
  local key=tostring(i)
  if not stages[key] then stages[key]={} end
  return stages[key]
end
local function audio(method,...)
  local a={row=ev.row,at=now,method=method,args={...}}
  table.insert(voices,a)
  table.insert(ev.audio,a)
end
WwiseAudioMgr=setmetatable({},{__index=function(_,k) return function(_,...) audio(k,...) end end})
NovaAPI={
  ImageDoColor=tween,SetImageColor=noop,
  SetRawImageColor=function(img,c) request(img,'alpha',c.a) end,
  SetSpriteRendererColor=function(s,c) s.color=c end,
  SetSpriteRendererSprite=function(s,tex) s.sprite=tex end,
  SpriteRendererDoColor=function(s,color,d)
    local tw=tween()
    function tw:SetEase(e)
      table.insert(ev.layers,{layer=s.name,sprite=s.sprite,from=s.color,to=color,ease=e,finish=now+micro(d)})
      return self
    end
    return tw
  end,
  GetAnimClipLength=function(_,names)
    ev.clip=names[1]
    ev.clipSeconds=assert(clipLengths[ev.clip],ev.clip)
    return ev.clipSeconds
  end,
  DoShakeEffect=function(_,a,b,loop) ev.shake={a,b,loop} end,
  StopShakeEffect=function() ev.stopShake=true end
}
local function sprite(name) return {name=name,transform={}} end
local bg=setmetatable({tbCharHeadAnim={node(),node(),node(),node(),node()}},{__index=Avg_1_BgCtrl})
function bg:GetCharHeadFrameRoot() return {gameObject=node()},{} end
local panel=setmetatable({nSpeedRate=1,nCurIndex=1,mapProcFunc={},tbStageBgCtrl={bg},
  tbAvgPreset=presets,tbAvgCharacter=characterPreset},{__index=AvgPanel})
local char=setmetatable({_panel=panel,mapPresetColor={normal=1,invisible=0}},{__index=Avg_2_CharCtrl})
function char:GetCharData(id)
  if actors[id] then return actors[id],false end
  local a={id=id,rtChar={},eftGrayAndTrans={},animator={},sprBodyA=sprite('bodyA'),
    sprBodyB=sprite('bodyB'),sprFaceA=sprite('faceA'),sprFaceB=sprite('faceB'),sprBlack=sprite('black'),fields={}}
  a.rawImage=a.fields
  actors[id]=a
  return a,true
end
function char:_SetPortrait(a,id,pose,face,index,head)
  a.sBody,a.sFace,a.stage,a.head=pose,face,index-1,head~=nil
  a.resource=panel:GetAvgCharReuseRes(id)
  a.sprBodyB.sprite,a.sprFaceB.sprite=self:GetAvgPortrait(a.resource,pose,face)
end
function char:GetAvgPortrait(id,pose,face)
  local key=id..'_'..pose..'_'
  return key..'001',face and key..face,nil,nil,key..'black'
end
function char:_SetPos(a,v,d,e)
  request(a.fields,'position',v,d,e)
  a.rtChar.anchoredPosition=v
end
function char:_SetColor(a,c,d,e) request(a.fields,'alpha',c.a,d,e) end
for name,field in pairs({_SetBright='blackAlpha',_SetScale='scale',_SetBlur='blur',_SetGray='gray',_SetSortOrder='order'}) do
  char[name]=function(_,a,v,d,e) if v~=nil then request(a.fields,field,v,d,e) end end
end
function char:_SetEmoji(a,v) if v and v~='none' then request(a.fields,'emojiRequest',v) end end
char._SetCharHeadOffset=noop
char._OptimizeUIEft=noop
function char:_SetCharHeadBg(a,v) request(a.fields,'frameBg',v) end
function char:_SetCharHeadFramePosScale(a,x,y,s,d)
  for i,k in ipairs({'frameX','frameY','frameScale'}) do
    local v=({x,y,s})[i]
    if v~=nil then request(a.fields,k,v,d) end
  end
end
function char:AddTimer(_,d,cb,_,_,_,a)
  if cb=='ClearCharData' then
    return after(d,function() if actors[a.id]==a then actors[a.id]=nil end end)
  end
  assert(cb=='_DelayDisableCharHeadFrameAnim')
end
function char:ClearCharData(_,a) actors[a.id]=nil end
local tr=setmetatable({_mapNode={tbAvgTrans={},tbAvgTransAnim={},imgCurtain={gameObject=node()},
    eft={DOEffectAndTransitionFade=tween}}},{__index=Avg_3_TransitionCtrl})
for i=1,6 do tr._mapNode.tbAvgTrans[i]=node() tr._mapNode.tbAvgTransAnim[i]=node() end
tr._LoadPreset_Transition=noop
tr._SetUIEffectAndTransition=noop
tr.GetAvgStageEffect=identity
function tr:AddTimer(_,d,cb,_,_,_,param)
  ev.transitionEnd=now+micro(d)
  return after(d,function() self[cb](self,nil,param) end)
end
local talk,pages,pageIndex,mainRole
EventManager={Hit=function(k,d)
  if k=='AvgClearAllChar' then assert(not d or d==0) actors={} mainRole=nil
  elseif k=='AvgClearTalk' then talk=nil pages=nil end
end}
function panel:AddTimer(_,interval,cb)
  assert(cb=='_onWaitComplete')
  ev.wait=micro(interval)
  return {Cancel=noop,SetSpeed=noop}
end
local function timed(p,i) if p[i+1]==true and p[i]>0 then return p[i] end return 0 end
local function surface(p,i) return p[i]==1 and 'foreground' or 'background' end
local function dispatch(cmd,p)
  if cmd=='SetChar' or cmd=='CtrlChar' or cmd=='SetCharHead' or cmd=='CtrlCharHead' then
    local id=p[({SetChar=4,CtrlChar=1,SetCharHead=6,CtrlCharHead=4})[cmd]]
    ev.actor=id
    local result=char[cmd](char,p)
    local a=actors[id]
    if cmd=='SetChar' then
      request(a.fields,'position',a.rtChar.anchoredPosition)
      request(a.fields,'scale',a.rtChar.localScale.x)
      request(a.fields,'gray',a.eftGrayAndTrans.effectFactor)
      request(a.fields,'blur',a.eftGrayAndTrans.blurFactor)
    end
    if a and #ev.layers>0 then a.fade={row=ev.row,start=now,layers=ev.layers} end
    if a and ev.shake then a.lastShake={row=ev.row,key=p[12],at=now} end
    return result
  elseif cmd=='SetTrans' then
    return tr:SetTrans(p)
  elseif cmd=='Wait' or cmd=='Clear' or cmd=='SetBGM' or cmd=='SetAudio' or cmd=='Comment' then
    return panel[cmd](panel,p)
  elseif cmd=='SetIntro' then return 0
  elseif cmd=='SetBg' then
    local s=stage(p[1])
    local key=surface(p,8)
    local old=s[key]
    s[key]={name=p[2],row=ev.row,fields={}}
    if old and p[5]>0 then
      local current=s[key]
      current.outgoing=old
      current.finish=now+micro(p[5])
      after(p[5],function() current.outgoing=nil end)
    end
    return timed(p,5)
  elseif cmd=='CtrlBg' or cmd=='CtrlStage' then
    assert(p[2]==nil and p[3]==nil,'pivot adjustment requires measured rect')
    local s=stage(p[1])
    local isBg=cmd=='CtrlBg'
    local target=isBg and assert(s[surface(p,15)],'missing surface').fields or s
    local fields=isBg and {[4]='x',[5]='y',[6]='scale',[7]='gray',[8]='alpha',[9]='brightness',[10]='blur',[16]='rotation'}
                         or {[4]='x',[5]='y',[6]='scale',[8]='brightness'}
    local j=isBg and 13 or 12
    for i=4,16 do if fields[i] and p[i]~=nil then request(target,fields[i],p[i],p[j],p[j-1]) end end
    if p[j-2] and p[j-2]~='none' then request(target,'shakeRequest',p[j-2]) end
    return timed(p,j)
  elseif cmd=='SetStage' then
    assert(p[2]<=3,'requires an Animator clip')
    local s=stage(p[1]+1)
    request(s,'visible',p[2]%2==0,p[4],p[3])
    return timed(p,4)
  elseif cmd=='SetFx' then return timed(p,8)
  elseif cmd=='SetTalkShake' then return timed(p,3)
  elseif cmd=='SetMainRoleTalk' then
    mainRole={row=ev.row,mode=p[1],pose=p[6],face=p[3],at=now}
    return timed(p,7)
  elseif cmd=='SetTalk' or cmd=='SetGoOn' then
    if cmd=='SetTalk' then
      pages=readPages(p)
      pageIndex=1
      talk={row=ev.row,mode=p[1],speaker=p[2]}
    else
      assert(pages and pages[pageIndex].kind=='Wait','SetGoOn without a Wait page')
      pageIndex=pageIndex+1
    end
    local page=assert(pages[pageIndex])
    talk.page=page
    ev.page=page
    ev.gate=page.auto and 'subtitleTimer' or 'external'
    ev.wait=micro(page.auto or holds[tostring(ev.row)] or defaultHold)
    return -1
  elseif cmd=='End' then ev.gate='end' return -1 end
  error('unmodeled command '..cmd)
end
function replay(rows)
  panel.tbAvgCfg=rows
  for _,r in ipairs(rows) do
    local name=r.cmd
    panel.mapProcFunc[name]={ctrl=panel,func=function(_,p)
      changes={}
      ev={row=panel.nCurIndex,cmd=name,at=now,changes=changes,layers={},audio={}}
      local result=dispatch(name,p)
      ev.result=result
      if result>0 then ev.wait=micro(result) end
      if result<0 and not ev.gate and not ev.wait then error('unresolved suspension '..ev.row) end
      capture(ev,p,actors,stages,talk,mainRole)
      return result
    end}
  end
  panel:RUN()
  while ev.gate~='end' do
    assert(ev.wait and ev.wait>=0)
    advance(now+ev.wait)
    if panel.timerWaiting then panel:_onWaitComplete() else panel:RUN() end
  end
end
