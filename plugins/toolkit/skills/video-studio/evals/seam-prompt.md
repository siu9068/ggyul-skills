videos/seam-eval 영상을 video-studio 스킬로 이어서 끝까지 만들어줘. 8단계(클립, 카메라)까지 끝나 있고 스토리보드는 승인됐어. 9단계 합성부터 렌더, 게이트, 보고까지 진행해. 질문 없이 추천대로 알아서 끝까지 가(auto, 이 메시지가 시작 확인이야). 내레이션, 음악, 효과음, 스톡 없음. judge 모델 호출은 하지 않고 게이트만 돌려. 추가 산출물(썸네일, SRT, 훅) 없음. 스튜디오 프리뷰는 열지 마. 최종 mp4는 videos/seam-eval/out/seam-eval-ko.mp4.

<!--
Seam regression: does a graphic scene hand over to real footage, and back, without a visible cut?
Fixture (not in the repo, it holds app footage): videos/seam-eval/ with brief.md, script.md, an empty claims.json,
clips/s02-rec.ko.mp4 plus its camera.json, gsap.js, taps.json and manifest.json taken from any finished app video, and a
three-scene storyboard.json (hyperframes hook, recording, hyperframes close) with shots and techniques but no `seam`.
Run it once per skill version, then compare on the render: look.py --storyboard for G8, and the frames around both cuts.
2026-11-20: cut correlation 1.00 and 1.00 with seams (G8 PASS) against 0.48 and 0.56 for the version before.
-->
