# track landmarks per frame for given time ranges -> track.json  {name: {frame_idx: [x,y]}}
import mediapipe as mp, numpy as np, subprocess, json, sys
from mediapipe.tasks.python import vision, BaseOptions
W,H,FPS=1920,1080,30
opt=vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path='pose.task'),running_mode=vision.RunningMode.VIDEO,num_poses=1)
# name, t0, t1, landmark ids (avg)
JOBS=[("w2_head",137.8,155.0,[0]),("w2_ankle",137.8,155.0,[27,28]),("w2_hip",137.8,155.0,[23,24]),("w2_sho",137.8,155.0,[11,12]),
("m_wristL",155.0,169.0,[15]),("m_wristR",155.0,169.0,[16]),("m_sho",155.0,169.0,[11,12]),
("w3_wrist",168.7,183.4,[15,16]),("w3_elbow",168.7,183.4,[13,14]),("w3_sho",168.7,183.4,[11,12])]
import os
out=json.load(open('track.json')) if os.path.exists('track.json') else {}
ranges={}
for n,t0,t1,ids in JOBS: ranges.setdefault((t0,t1),[]).append((n,ids))
for (t0,t1),jobs in ranges.items():
    lm=vision.PoseLandmarker.create_from_options(opt)
    p=subprocess.Popen(["ffmpeg","-v","error","-ss",str(t0),"-i","dl/v.mp4","-t",str(t1-t0),"-vf",f"scale={W}:{H},fps={FPS}","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
    i=0
    while True:
        b=p.stdout.read(W*H*3)
        if len(b)<W*H*3: break
        img=mp.Image(image_format=mp.ImageFormat.SRGB,data=np.frombuffer(b,np.uint8).reshape(H,W,3))
        r=lm.detect_for_video(img,int(i*1000/FPS))
        f=int(round(t0*FPS))+i
        if r.pose_landmarks:
            L=r.pose_landmarks[0]
            for n,ids in jobs:
                vis=min(L[k].visibility for k in ids)
                out.setdefault(n,{})[f]=[float(np.mean([L[k].x for k in ids])*W),float(np.mean([L[k].y for k in ids])*H),float(vis)]
        i+=1
    print(t0,t1,i,{n:len(out.get(n,{})) for n,_ in jobs},flush=True)
json.dump(out,open('track.json','w'))
