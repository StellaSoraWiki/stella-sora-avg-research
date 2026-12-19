// Local-only diagnostic renderer. Inputs are exported model files and explicit sampling times.
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const [root, libs, output, actor, motion, requested] = process.argv.slice(2);
const frames = requested.split(',').map(Number);
if (![actor,motion].every(s=>/^[\w-]+$/.test(s)) ||
    !frames.every((f,i)=>Number.isInteger(f) && f >= 0 && (!i || f > frames[i-1]))) {
  throw Error('Expected actor, motion, and increasing frame indices at 60 Hz');
}
const scripts = ['avg-core.min.js','avg-pixi.min.js','avg-cubism4.min.js'];
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
async function run() {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM,
    args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
  try {
    const page = await browser.newPage();
    page.on('pageerror', e=>console.error(e.message));
    page.on('console', m=>{if (['error','warning'].includes(m.type())) console.error(m.text().slice(0,240))});
    const origin = 'https://assets.invalid';
    await page.route('**/*', async route=>{
      const url = new URL(route.request().url());
      if (url.origin !== origin) return route.abort();
      if (url.pathname === '/') return route.fulfill({contentType:'text/html',body:'<!doctype html><body></body>'});
      const file = path.resolve(root,'.'+decodeURIComponent(url.pathname));
      if (!file.startsWith(path.resolve(root)+path.sep) || !fs.existsSync(file)) return route.abort();
      return route.fulfill({path:file});
    });
    await page.goto(origin);
    const versions = {};
    for (const name of scripts) {
      const file = path.join(libs,name);
      versions[name] = hash(fs.readFileSync(file));
      await page.addScriptTag({path:file});
    }
    const info = await page.evaluate(async ({actor,motion})=>{
      const model = await PIXI.live2d.Live2DModel.from('/'+actor+'/model.model3.json',
        {autoUpdate:false,autoInteract:false,motionPreload:'NONE'});
      const renderer = new PIXI.Renderer({width:768,height:768,backgroundAlpha:0,preserveDrawingBuffer:true});
      const stage = new PIXI.Container();
      stage.addChild(model);
      const {width,height} = model.internalModel;
      model.anchor.set(0.5);
      model.position.set(384,384);
      model.scale.set(768/Math.max(width,height));
      const im = model.internalModel;
      im.updateNaturalMovements = ()=>{};
      if (!await model.motion(motion,0,3)) throw Error('Failed to start '+motion);
      let step = -1;
      window.sample = frame=>{
        while (step < frame) {
          step++;
          im.update(1000/60,(step+1)*1000/60);
        }
        renderer.render(stage);
        return renderer.view.toDataURL().split(',')[1];
      };
      return {width,height,physics:!!im.physics,textureCount:model.textures.length};
    },{actor,motion});
    console.log(actor,motion,info);
    fs.mkdirSync(output,{recursive:true});
    const report = {actor,motion,hz:60,info,versions,browser:browser.version(),frames:[]};
    for (const frame of frames) {
      const png = Buffer.from(await page.evaluate(f=>window.sample(f),frame),'base64');
      const file = actor+'-'+motion+'-'+String(frame).padStart(4,'0')+'.png';
      fs.writeFileSync(path.join(output,file),png);
      report.frames.push({frame,file,sha256:hash(png)});
    }
    fs.writeFileSync(path.join(output,actor+'-'+motion+'.json'),JSON.stringify(report,null,2)+'\n');
  } finally { await browser.close(); }
}
run().catch(e=>{console.error(e);process.exitCode=1});
