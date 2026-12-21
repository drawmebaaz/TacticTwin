"""Pure CV/analytics components; YOLO lives in pipeline.py."""
from __future__ import annotations
from dataclasses import dataclass
from collections import defaultdict, deque
from pathlib import Path
import json
import cv2
import numpy as np

@dataclass
class Detection:
    track_id: int
    kind: str
    xyxy: tuple[float, float, float, float]
    confidence: float = 1.0
    team: int = -1
    def foot(self) -> tuple[float, float]:
        x1,y1,x2,y2 = self.xyxy
        return ((x1+x2)/2,y2)
    def center(self) -> tuple[float, float]:
        x1,y1,x2,y2 = self.xyxy
        return ((x1+x2)/2,(y1+y2)/2)

class TeamClassifier:
    """Online two-cluster jersey classifier. Returns -1 until initialized."""
    def __init__(self, min_samples=12, max_samples=200):
        self.samples=[]
        self.min_samples=min_samples
        self.max_samples=max_samples
        self.centers=None
        self.history=defaultdict(lambda:deque(maxlen=9))

    @staticmethod
    def jersey_color(frame, box):
        h,w=frame.shape[:2]
        x1,y1,x2,y2=map(int,box)
        x1=max(0,min(x1,w-1));x2=max(0,min(x2,w))
        y1=max(0,min(y1,h-1));y2=max(0,min(y2,h))
        if x2-x1<6 or y2-y1<12: return None
        # Upper central torso; remove green background and extreme saturation/value outliers.
        a=frame[y1+int((y2-y1)*.16):y1+int((y2-y1)*.48), x1+int((x2-x1)*.25):x1+int((x2-x1)*.75)]
        if a.size<30:return None
        hsv=cv2.cvtColor(a,cv2.COLOR_BGR2HSV)
        mask=~((hsv[:,:,0]>=34)&(hsv[:,:,0]<=95)&(hsv[:,:,1]>45))
        pixels=a[mask]
        if len(pixels)<12: pixels=a.reshape(-1,3)
        if len(pixels)<12:return None
        return np.median(cv2.cvtColor(pixels.reshape(-1,1,3).astype(np.uint8),cv2.COLOR_BGR2LAB).reshape(-1,3),axis=0).astype(np.float32)

    def observe(self, frame, players):
        colors={}
        for p in players:
            c=self.jersey_color(frame,p.xyxy)
            if c is not None:
                colors[p.track_id]=c
                if self.centers is None and len(self.samples)<self.max_samples:self.samples.append(c)
        if self.centers is None and len(self.samples)>=self.min_samples:
            data=np.asarray(self.samples,np.float32)
            # OpenCV KMeans avoids extra dependency.
            _,labels,centers=cv2.kmeans(data,2,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,.2),8,cv2.KMEANS_PP_CENTERS)
            if min(np.bincount(labels.reshape(-1),minlength=2))>=2:
                # deterministic numbering by LAB lightness
                self.centers=centers[np.argsort(centers[:,0])]
        for p in players:
            if self.centers is not None and p.track_id in colors:
                d=np.linalg.norm(self.centers-colors[p.track_id],axis=1)
                self.history[p.track_id].append(int(np.argmin(d)))
            if self.history[p.track_id]:
                p.team=int(np.bincount(self.history[p.track_id],minlength=2).argmax())
        return players

class CameraMotion:
    """Estimate frame-to-frame translation via sparse Lucas-Kanade optical flow."""
    def __init__(self,scale=1.0,interval=1):
        if not 0<scale<=1 or interval<1:raise ValueError('Invalid camera flow scale or interval')
        self.scale=float(scale)
        self.interval=int(interval)
        self.counter=0
        self.prev=None
        self.shift=np.zeros(2,dtype=float)
        self.cumulative=np.zeros(2,dtype=float)
    def update(self,frame):
        self.counter+=1
        if (self.counter-1)%self.interval:
            self.shift[:]=0
            return self.shift.copy()
        if self.scale<1.:
            size=(max(1,round(frame.shape[1]*self.scale)),max(1,round(frame.shape[0]*self.scale)))
            img=cv2.resize(frame,size,interpolation=cv2.INTER_AREA)
        else:img=frame
        gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
        if self.prev is not None:
            pts=cv2.goodFeaturesToTrack(self.prev,maxCorners=250,qualityLevel=.015,minDistance=12,blockSize=5)
            if pts is not None and len(pts)>=8:
                nxt,status,_=cv2.calcOpticalFlowPyrLK(self.prev,gray,pts,None,winSize=(21,21),maxLevel=3)
                if nxt is not None and status is not None:
                    mask=status.reshape(-1)==1
                    if np.sum(mask)>=8:
                        delta=(nxt[mask]-pts[mask]).reshape(-1,2)
                        self.shift=np.median(delta,axis=0)/self.scale
                        self.cumulative+=self.shift
                    else:self.shift[:]=0
                else:self.shift[:]=0
            else:self.shift[:]=0
        self.prev=gray
        return self.shift.copy()

class PitchMapper:
    """Manual four-or-more point calibration; valid for fixed-camera footage."""
    def __init__(self,path=None):
        self.H=None
        self.width=105.0
        self.height=68.0
        if path:
            conf=json.loads(Path(path).read_text(encoding='utf-8'))
            src=np.asarray(conf['image_points'],dtype=np.float32)
            dst=np.asarray(conf['pitch_points_m'],dtype=np.float32)
            if src.shape!=dst.shape or src.ndim!=2 or src.shape[1]!=2 or len(src)<4:
                raise ValueError('Calibration must contain at least four corresponding [x,y] points')
            if len(src)==4:self.H=cv2.getPerspectiveTransform(src,dst)
            else:self.H,_=cv2.findHomography(src,dst,cv2.RANSAC)
            if self.H is None:raise ValueError('Calibration homography could not be computed')
            self.width=float(conf.get('pitch_length_m',105))
            self.height=float(conf.get('pitch_width_m',68))
    def project_many(self, points):
        """Project all detections in one OpenCV call, rather than one call/player.

        Returns None for invalid projections, preserving project() semantics.
        """
        if self.H is None:
            return [None] * len(points)
        if not points:
            return []
        coords = np.asarray(points, dtype=np.float32).reshape(-1, 1, 2)
        projected = cv2.perspectiveTransform(coords, self.H).reshape(-1, 2)
        return [tuple(map(float, point)) if np.isfinite(point).all() else None
                for point in projected]

    def project(self,pt):
        return self.project_many([pt])[0]

class MovementStats:
    def __init__(self,fps,calibrated=False):
        self.fps=float(fps)
        self.calibrated=calibrated
        self.last={}
        self.distance=defaultdict(float)
        self.speed=defaultdict(float)
    def update(self, players, frame_index, mapper, camera_translation, projected_positions=None):
        for p in players:
            if mapper.H is not None:
                pos = (projected_positions.get(id(p)) if projected_positions is not None
                       else mapper.project(p.foot()))
            else:
                pos = np.asarray(p.foot()) - camera_translation
            if pos is None:continue
            pos=np.asarray(pos,dtype=float)
            prev=self.last.get(p.track_id)
            if prev is not None:
                prev_idx,prev_pos=prev
                dt=(frame_index-prev_idx)/self.fps
                if dt>0 and dt<2:
                    displacement=float(np.linalg.norm(pos-prev_pos))
                    # Do not count tracker ID swaps, extreme jumps or poor homography as a sprint.
                    if displacement/dt < (12 if self.calibrated else 500):
                        self.distance[p.track_id]+=displacement
                        instant=displacement/dt
                        self.speed[p.track_id]=.7*self.speed[p.track_id]+.3*instant
            self.last[p.track_id]=(frame_index,pos)

class Possession:
    def __init__(self,max_distance_px=80):
        self.max_distance_px=max_distance_px
        self.counts=np.zeros(2,dtype=int)
        self.unknown=0
        self.owner=None
        self.team=None
    def update(self,players,ball):
        self.owner=None
        self.team=None
        if ball is not None and players:
            bx,by=ball.center()
            choices=[]
            for p in players:
                foot=np.asarray(p.foot())
                x1,y1,x2,y2=p.xyxy
                # Allow contact near the bottom half of player bbox.
                nearest=np.clip([bx,by],[x1,(y1+y2)/2],[x2,y2])
                d=min(float(np.linalg.norm(np.array([bx,by])-nearest)),float(np.linalg.norm(np.array([bx,by])-foot)))
                if d<=max(self.max_distance_px,(y2-y1)*.6):choices.append((d,p))
            if choices:
                _,p=min(choices,key=lambda t:t[0]);self.owner=p.track_id
                self.team=p.team if p.team in (0,1) else None
        if self.team is None:self.unknown+=1
        else:self.counts[self.team]+=1
        return self.owner,self.team
    def percentages(self):
        n=int(self.counts.sum())
        return [round(100*int(x)/n,1) if n else 0.0 for x in self.counts]

def draw(frame, players, referees, balls, stats, possession, motion, index, fps, mapper):
    out=frame.copy()
    colors=[(255,100,50),(60,200,255)]
    for p in players+referees+balls:
        x1,y1,x2,y2=map(int,p.xyxy)
        color=(255,255,255) if p.kind=='ball' else ((170,50,230) if p.kind=='referee' else colors[p.team] if p.team in (0,1) else (100,220,100))
        cv2.rectangle(out,(x1,y1),(x2,y2),color,2)
        tag=f'{p.kind} #{p.track_id}'
        if p.kind=='player' and p.team in (0,1):tag+=f' T{p.team+1}'
        if p.kind=='player' and mapper.H is not None:tag+=f' {stats.speed[p.track_id]*3.6:.1f}km/h'
        if p.track_id==possession.owner and p.kind=='player':tag+=' BALL'
        cv2.putText(out,tag,(max(0,x1),max(16,y1-7)),cv2.FONT_HERSHEY_SIMPLEX,.45,color,2,cv2.LINE_AA)
    h,w=out.shape[:2]
    # Blend just the HUD rectangle. The old version allocated two full-frame
    # copies and called addWeighted on every pixel, including the untouched pitch.
    hud_w, hud_h = min(w,471),min(h,101)
    hud = out[:hud_h,:hud_w]
    overlay = np.empty_like(hud)
    overlay[:] = (15,20,23)
    cv2.addWeighted(overlay,.72,hud,.28,0,dst=hud)
    vals=possession.percentages()
    texts=[f'Frame {index}  {index/fps:.1f}s',f'Possession (detected frames): T1 {vals[0]:.1f}% / T2 {vals[1]:.1f}%',f'Camera flow: dx={motion[0]:.1f}px dy={motion[1]:.1f}px']
    for i,t in enumerate(texts):cv2.putText(out,t,(10,25+i*25),cv2.FONT_HERSHEY_SIMPLEX,.54,(250,250,250),1,cv2.LINE_AA)
    return out
