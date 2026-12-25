// Film chain: HDR scene, bloom, shallow focus, grade.
import * as T from 'three';

export function makePost(R) {
  const HF = T.HalfFloatType, rt = o => new T.WebGLRenderTarget(4, 4, {type: HF, depthBuffer: false, ...o});
  const A = rt({depthBuffer: true, samples: 4}); A.depthTexture = new T.DepthTexture(4, 4, T.UnsignedIntType);
  const DF = rt(), BL = [0, 1, 2, 3, 4].map(() => rt()), UP = [0, 1, 2, 3].map(() => rt());
  const S = new T.Scene(), C = new T.Camera(), Q = new T.Mesh(new T.PlaneGeometry(2, 2)); Q.frustumCulled = false; S.add(Q);
  const U = {tC: {value: A.texture}, tD: {value: A.depthTexture}, tF: {value: DF.texture}, tB: {value: null}, src: {value: null}, src2: {value: null}, ts: {value: new T.Vector2()}, PI: {value: new T.Matrix4()}, foc: {value: 10}, K: {value: .01}, H: {value: 800}, t: {value: 0}, fade: {value: 0}, asp: {value: 1}, grim: {value: 0}};
  const pass = f => new T.ShaderMaterial({uniforms: U, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: 'varying vec2 u;vec3 ok(vec3 c){return any(isnan(c))||any(isinf(c))?vec3(0.):clamp(c,0.,24.);}' + f});
  const Z = 'uniform sampler2D tD;uniform mat4 PI;uniform float foc,K,H;float dz(vec2 q){vec4 c=PI*vec4(vec3(q,texture2D(tD,q).r)*2.-1.,1.);return -c.z/c.w;}float coc(float z){float b=.013*H;return z>70.?b*.55*smoothstep(0.,.004,K):clamp(K*H*(z-foc)/max(z,.1),-b,b);}';
  const pB = pass('uniform sampler2D src;uniform vec2 ts;void main(){vec3 c=vec3(0.);for(int x=-1;x<2;x+=2)for(int y=-1;y<2;y+=2)c+=ok(texture2D(src,u+vec2(x,y)*ts*.75).rgb);c*=.25;float l=max(c.r,max(c.g,c.b));gl_FragColor=vec4(c*smoothstep(.85,1.9,l),1.);}');
  const pDn = pass('uniform sampler2D src;uniform vec2 ts;void main(){vec3 c=texture2D(src,u).rgb*4.;for(int x=-1;x<2;x+=2)for(int y=-1;y<2;y+=2)c+=texture2D(src,u+vec2(x,y)*ts).rgb;gl_FragColor=vec4(c/8.,1.);}');
  const pUp = pass('uniform sampler2D src,src2;uniform vec2 ts;void main(){vec3 c=vec3(0.);for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)c+=texture2D(src,u+vec2(x,y)*ts).rgb*(x==0?2.:1.)*(y==0?2.:1.);gl_FragColor=vec4(c/16.*.95+texture2D(src2,u).rgb,1.);}');
  const pDf = pass(Z + 'uniform sampler2D tC;float hs(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}void main(){float c0=coc(dz(u)),n=1.;vec3 s=min(ok(texture2D(tC,u).rgb),vec3(12.));float mx=.013*H,r0=hs(gl_FragCoord.xy)*6.2832,cov=abs(c0);for(int i=0;i<26;i++){float k=sqrt((float(i)+.5)/26.),a=r0+float(i)*2.39996;vec2 q=u+vec2(cos(a),sin(a))*k*mx/vec2(H*(1./float(textureSize(tD,0).y))*float(textureSize(tD,0).x),H);float c=coc(dz(q));float need=k*mx;float w=smoothstep(need-1.5,need+1.5,(c>c0?min(abs(c),abs(c0)*1.5+.5):abs(c)));s+=min(ok(texture2D(tC,q).rgb),vec3(12.))*w;n+=w;cov=max(cov,w*abs(c)*step(c,c0));}gl_FragColor=vec4(s/n,smoothstep(.6,2.6,cov));}');
  const pOut = pass(`uniform sampler2D tC,tF,tB;uniform float t,fade,asp,grim;
    vec3 agx(vec3 v){const mat3 m=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);v=m*max(v,vec3(1e-6));v=clamp(log2(v),-12.47393,4.026069);v=(v+12.47393)/16.5;vec3 a=v*v,b=a*a;v=15.5*b*a-40.14*b*v+31.96*b-6.868*a*v+.4298*a+.1191*v-.00232;float l=dot(v,vec3(.2126,.7152,.0722));v=pow(max(v,vec3(0.)),vec3(1.36));v=l+(v-l)*1.10;const mat3 n=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);return n*v;}
    void main(){vec3 c=ok(texture2D(tC,u).rgb);vec4 f=texture2D(tF,u);c=mix(c,f.rgb,f.a);c+=texture2D(tB,u).rgb*.085;c*=1.62;vec2 q=(u-.5)*vec2(min(asp,1.)*.9+.1,1.);c*=1.-smoothstep(.22,.85,length(q))*.55;c=agx(c);
    float l=dot(c,vec3(.3,.6,.1));c=mix(c,c*vec3(1.05,1.0,.92)+vec3(-.006,.004,.014),.8);c=mix(c,vec3(l)*vec3(.92,.96,1.02),grim);
    float g=fract(sin(dot(gl_FragCoord.xy+fract(t)*91.,vec2(12.9898,78.233)))*43758.5453);c+=(g-.5)*.022;c*=1.-fade;gl_FragColor=vec4(clamp(c,0.,1.),1.);}`);
  const blit = (m, to) => { Q.material = m; R.setRenderTarget(to); R.render(S, C); };
  return {
    U, A,
    size(w, h) { A.setSize(w, h); DF.setSize(w >> 1, h >> 1); BL.forEach((b, i) => b.setSize(Math.max(1, w >> (i + 1)), Math.max(1, h >> (i + 1)))); UP.forEach((b, i) => b.setSize(Math.max(1, w >> (i + 1)), Math.max(1, h >> (i + 1)))); U.H.value = h; U.asp.value = w / h; },
    draw(scene, cam) {
      R.setRenderTarget(A); R.render(scene, cam); U.PI.value.copy(cam.projectionMatrixInverse);
      blit(pDf, DF);
      for (let i = 0; i < 5; i++) { const s = i ? BL[i - 1] : A; U.src.value = s.texture; U.ts.value.set(1 / s.width, 1 / s.height); blit(i ? pDn : pB, BL[i]); }
      let s = BL[4]; for (let i = 3; i >= 0; i--) { U.src.value = s.texture; U.src2.value = BL[i].texture; U.ts.value.set(1 / s.width, 1 / s.height); blit(pUp, UP[i]); s = UP[i]; }
      U.tB.value = s.texture; blit(pOut, null);
    },
  };
}
