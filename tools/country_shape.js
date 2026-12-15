const topo=require(process.env.NATPOSTER+'/node_modules/world-atlas/countries-50m.json');const tc=require(process.env.NATPOSTER+'/node_modules/topojson-client');
const [id,bx,by,bw,bh]=[process.argv[2],...process.argv.slice(3).map(Number)];
const f=tc.feature(topo,topo.objects.countries).features.find(f=>f.id===id);
const k=Math.cos(35*Math.PI/180);const pr=([lo,la])=>[lo*k,-la];
let polys=f.geometry.type==='Polygon'?[f.geometry.coordinates]:f.geometry.coordinates;
// drop tiny islands
const area=r=>{let a=0;for(let i=0;i<r.length-1;i++)a+=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];return Math.abs(a/2)};
polys=polys.filter(p=>area(p[0])>0.8);
const pts=polys.flatMap(p=>p[0].map(pr));const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);
const [x0,x1,y0,y1]=[Math.min(...xs),Math.max(...xs),Math.min(...ys),Math.max(...ys)];
const s=Math.min(bw/(x1-x0),bh/(y1-y0));const ox=bx+(bw-(x1-x0)*s)/2,oy=by+(bh-(y1-y0)*s)/2;
const T=p=>{const [x,y]=pr(p);return [(ox+(x-x0)*s).toFixed(1),(oy+(y-y0)*s).toFixed(1)]};
const d=polys.map(p=>'M'+p[0].map(q=>T(q).join(',')).join('L')+'Z').join('');
const city=process.argv.slice(7).map(Number);
console.log(JSON.stringify({d,city:city.length?T(city):null}));
