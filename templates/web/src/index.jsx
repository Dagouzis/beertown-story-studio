import React, {useLayoutEffect, useMemo} from 'react';
import {Composition, registerRoot, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useFrame, useThree} from '@react-three/fiber';
import * as T from 'three';
import timeline from '../timeline.json';
import data from '../scene.json';

// Blender 和网页共用右手系，Z 向上。所有帧都从初始姿势算起，倒着拖也一样。
const {fps, width, height, total_frames} = timeline;
const NEAR = .075, FAR = 250;
const color = (value) => new T.Color('#' + value);

function fabric() {
  const n = 128, bytes = new Uint8Array(n * n * 4);
  // 固定的平铺细纹，仅影响材质。纹理跟随物体，不随屏幕游动。
  let seed = 48271;
  for (let i = 0; i < n*n; i++) {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    const x = i % n, y = Math.floor(i / n);
    const weave = ((x + y) % 4 < 2) ? 32 : -32;
    bytes.set([seed >>> 24, 128 + weave + (seed >>> 27) - 16, 128, 255], 4*i);
  }
  const tex = new T.DataTexture(bytes, n, n);
  tex.wrapS = tex.wrapT = T.RepeatWrapping;
  tex.magFilter = T.LinearFilter;
  tex.minFilter = T.LinearMipMapLinearFilter;
  tex.generateMipmaps = tex.needsUpdate = true;
  return tex;
}

function surface(code, texture) {
  const [kind, hex] = code.includes(':') ? code.split(':') : ['plain', code];
  const c = color(hex);
  const [roughness, metalness, emission] = ({
    glass:[.17,.21,.11], metal:[.34,.46,.025], skin:[.63,.01,.095],
    hair:[.38,.02,.028], glow:[.44,0,1.50], ink:[.84,0,.73],
    cloth:[.86,0,.026], stone:[.81,0,.015]
  })[kind] ?? [.66,0,.028];
  const m = new T.MeshStandardMaterial({
    color:kind === 'ink' ? c.clone().multiplyScalar(.3) : c, roughness, metalness,
    emissive:c, emissiveIntensity:emission, side:T.DoubleSide
  });
  const cloth = kind === 'cloth';
  if (cloth || kind === 'stone' || kind === 'metal') {
    m.customProgramCacheKey = () => 'town-weave';
    m.onBeforeCompile = (shader) => {
      shader.uniforms.fiberMap = {value:texture};
      shader.uniforms.grain = {value:new T.Vector3(cloth ? .58 : .15, cloth ? .24 : .10, cloth ? .3 : 0)};
      shader.vertexShader = 'varying vec3 localPoint;\n' + shader.vertexShader.replace(
        '#include <begin_vertex>', '#include <begin_vertex>\nlocalPoint = position;');
      shader.fragmentShader = 'uniform sampler2D fiberMap; uniform vec3 grain; varying vec3 localPoint;\n' +
        shader.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
          vec2 uvTown = grain.x * (localPoint.xz + localPoint.y * vec2(.52, .81));
          vec2 texTown = texture2D(fiberMap, uvTown).rg - .5;
          diffuseColor.rgb *= 1. + dot(texTown, grain.yz);
        `);
    };
  }
  return m;
}

function stage() {
  const scene = new T.Scene();
  const nodes = data.nodes.map(item => {
    const node = new T.Group();
    node.name = item.name;
    return node;
  });
  data.nodes.forEach(({parent}, i) => (parent < 0 ? scene : nodes[parent]).add(nodes[i]));
  const tex = fabric();
  const surfaces = new Map();
  for (const {node, mat, smooth, vertices, triangles} of data.geometry) {
    if (!surfaces.has(mat)) surfaces.set(mat, surface(mat, tex));
    const source = new T.BufferGeometry();
    source.setAttribute('position', new T.Float32BufferAttribute(vertices, 3));
    source.setIndex(triangles);
    const g = smooth ? source : source.toNonIndexed();
    g.computeVertexNormals();
    const mesh = new T.Mesh(g, surfaces.get(mat));
    mesh.castShadow = !mat.startsWith('glow:');
    mesh.receiveShadow = true;
    nodes[node].add(mesh);
  }
  scene.fog = new T.Fog(0x88c9df, 13, 115);
  const hemi = new T.HemisphereLight(0xe6f5ff, 0xffdbc3, 1.28);
  hemi.position.set(0,0,1);
  const sun = new T.DirectionalLight(0xffedcc, 3.05);
  sun.target.position.set(0,1,3.8);
  sun.position.set(-12,-9,21.8);
  sun.castShadow = true;
  Object.assign(sun.shadow.camera,{left:-21,right:21,top:24,bottom:-21,near:.05,far:59});
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.mapSize.set(2048,2048);
  Object.assign(sun.shadow,{bias:-.00014,normalBias:.026,radius:2.9,intensity:.91});
  const rim = new T.DirectionalLight(0x92e4ff, 1.34);
  rim.position.set(3,8,6);
  const fill = new T.DirectionalLight(0xfff2ec, .77);
  fill.position.set(6,-10,3);
  scene.add(hemi, sun, sun.target, rim, fill);
  return {scene, nodes, dispose() {
    scene.traverse(o => o.geometry?.dispose());
    surfaces.forEach(m => m.dispose());
    tex.dispose();
    sun.shadow.dispose();
  }};
}

function pose(nodes, camera, shot, aspect) {
  data.nodes.forEach(({p,r,sc}, i) => {
    const obj = nodes[i];
    obj.position.fromArray(p);
    obj.rotation.set(...r,'ZYX');
    obj.scale.fromArray(sc);
    obj.visible = sc.some(Boolean);
  });
  for (const [id,x,y,z,a,b,c,sx,sy,sz] of shot.moves) {
    const obj = nodes[id];
    obj.position.set(x,y,z);
    obj.rotation.set(a,b,c,'ZYX');
    obj.scale.set(sx,sy,sz);
    obj.visible = !!(sx || sy || sz);
  }
  const [x,y,z,tx,ty,tz,lens,roll] = shot.cam;
  camera.aspect = aspect;
  camera.fov = 2 * Math.atan(18 / (aspect * lens)) * 180 / Math.PI;
  camera.position.set(x,y,z);
  camera.up.set(0,0,1);
  camera.lookAt(tx,ty,tz);
  camera.rotateZ(roll);
  camera.updateMatrixWorld();
  camera.updateProjectionMatrix();
}

// 单次深度渲染。天空由视线仰角决定，景深按镜头的对焦距离计算。
function lensPass(gl, w, h) {
  const target = new T.WebGLRenderTarget(w,h,{
    samples:Math.min(2,gl.capabilities.maxSamples),
    type:gl.extensions.has('EXT_color_buffer_float') ? T.HalfFloatType : T.UnsignedByteType,
    depthTexture:new T.DepthTexture(w,h)
  });
  const uniforms = {
    screen:{value:target.texture}, depth:{value:target.depthTexture},
    clip:{value:new T.Vector2(NEAR,FAR)}, stepUV:{value:new T.Vector2(1/w,1/h)},
    viewZ:{value:new T.Vector3()}, aperture:{value:new T.Vector2()}
  };
  const pass = new T.ShaderMaterial({
    uniforms, depthTest:false, depthWrite:false,
    vertexShader:`varying vec2 xy;
      void main(){xy=uv; gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`
      uniform sampler2D screen, depth;
      uniform vec2 clip, stepUV, aperture;
      uniform vec3 viewZ;
      varying vec2 xy;
      float distAt(vec2 p){
        float d=texture2D(depth,p).x;
        return clip.x*clip.y/(clip.y-d*(clip.y-clip.x));
      }
      vec3 readPixel(vec2 p, float d){
        if(d < clip.y*.995) return texture2D(screen,p).rgb;
        float angle=dot(viewZ,vec3(p*2.-1.,1.));
        vec3 sky=mix(vec3(.23,.82,.89),vec3(.019,.535,.79),smoothstep(-.14,.34,angle));
        return mix(sky, vec3(.003,.207,.511),smoothstep(.32,1.12,angle));
      }
      void main(){
        float d=distAt(xy);
        float blur=min(6.,abs(1./max(d,.5)-1./aperture.x)*aperture.y);
        vec3 sum=readPixel(xy,d)*2.;
        float weights=2., shade=0.;
        for(int i=0;i<12;i++){
          float a=float(i)*2.399963;
          vec2 delta=vec2(cos(a),sin(a))*stepUV*sqrt((float(i)+.5)/12.);
          if(blur>.25) {
            vec2 p=xy+delta*blur;
            float z=distAt(p);
            float weight=step(d*.91,z);
            sum+=readPixel(p,z)*weight;
            weights+=weight;
          }
          float occlusion=d-distAt(xy+delta*clamp(88./max(d,.3),7.,24.));
          shade+=smoothstep(.012,.125,occlusion)*(1.-smoothstep(.21,.94,occlusion));
        }
        vec3 c=sum/weights * (1.-.040*shade);
        c+=vec3(.0015,.0025,.0055);
        vec3 high=max(c-.66,vec3(0.));
        c=min(c,vec3(.66))+.34*(1.-exp(-high/.34));
        vec2 v=2.*xy-1.;
        c*=1.-.285*smoothstep(.23,1.85,dot(v,v));
        gl_FragColor=vec4(c,1.);
        #include <colorspace_fragment>
      }`
  });
  const screen = new T.Scene(), flat = new T.OrthographicCamera(-1,1,1,-1,0,1);
  const quad = new T.PlaneGeometry(2,2);
  screen.add(new T.Mesh(quad, pass));
  return {
    render(scene,camera,cam) {
      const e = camera.matrixWorld.elements;
      uniforms.viewZ.value.set(e[2]*18/cam[6],e[6]*18/(cam[6]*camera.aspect),-e[10]);
      uniforms.aperture.value.set(Math.max(.25,cam[8]),Math.min(96,cam[6]*cam[6]*.021)*w/1080);
      gl.setRenderTarget(target);
      gl.render(scene,camera);
      gl.setRenderTarget(null);
      gl.render(screen,flat);
    },
    dispose(){quad.dispose(); pass.dispose(); target.dispose();}
  };
}

function World({frame,w,h}) {
  const {gl, invalidate} = useThree();
  const setup = useMemo(stage,[]);
  const cam = useMemo(() => new T.PerspectiveCamera(50,w/h,NEAR,FAR),[w,h]);
  const post = useMemo(() => lensPass(gl,w,h),[gl,w,h]);
  const shot = data.frames[frame];
  if (!shot) throw Error('本帧没有场景数据，请重新执行预览。');
  useLayoutEffect(() => {
    pose(setup.nodes,cam,shot,w/h);
    invalidate();
  }, [shot,setup,cam,w,h,invalidate]);
  // 这里仅合成当前帧，不读取系统时钟或累加动画。所有动作由 Remotion 帧号决定。
  useFrame(() => {post.render(setup.scene,cam,shot.cam);}, 1);
  useLayoutEffect(() => () => setup.dispose(),[setup]);
  useLayoutEffect(() => () => post.dispose(),[post]);
  return null;
}

function Town() {
  const f = useCurrentFrame();
  const {width:w, height:h} = useVideoConfig();
  return <ThreeCanvas width={w} height={h} frameloop="demand" flat dpr={1}
    shadows={{enabled:true,type:T.PCFShadowMap}} gl={{antialias:false}}>
    <World frame={f} w={w} h={h}/>
  </ThreeCanvas>;
}
function Root() {
  return <Composition id="Town" component={Town} width={width} height={height}
    fps={fps} durationInFrames={total_frames}/>;
}
registerRoot(Root);
