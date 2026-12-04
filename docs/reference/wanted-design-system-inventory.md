# Wanted Design System — 전체 요소 인벤토리

> Figma 파일: [Wanted Design System (Community)](https://www.figma.com/design/uOPoUKFrhZEAgKLcqEZaKV/Wanted-Design-System--Community-)
> `fileKey`: `uOPoUKFrhZEAgKLcqEZaKV`
> 공식 문서: https://montage.wanted.co.kr/docs (컴포넌트 설명에 문서 링크가 임베드되어 있음)
> 수집 방법: Figma MCP (`get_metadata` 전 페이지 덤프 + `get_design_context` 샘플링)
> 작성일: 2026-08-26

---

## 0. 파일 구조 요약

| 페이지 | Node ID | 내용 |
| --- | --- | --- |
| Overview | `0:1` | 썸네일, 디자인 시스템 소개/가이드 (컴포넌트 없음) |
| 1 Theme | `16222:137703` | Logo, Icon |
| 2 Element | `16222:137704` | Basic(Ratio), Spacing(Safe Area), Decorate(Gradient, Interaction) |
| 3 Component | `16222:137705` | 8개 카테고리 UI 컴포넌트 |
| Resource | `1173:12995` | 문서용 내부 애셋 (Badge, Inspect) |

### 물량 요약

| 구분 | 컴포넌트 세트 | 컴포넌트(변형) |
| --- | --- | --- |
| 1 Theme — Logo | 20 | 41 |
| 1 Theme — Icon | 221 | 339 |
| 2 Element | 12 | 54 |
| 3 Component | 109 | 865 |
| Resource | 3 | 10 |
| **합계** | **365** | **1,309** |

- 외부 라이브러리 구독 없음 (`libraries_added_to_file` = 비어 있음). 모든 스타일·변수는 이 파일 로컬.
- 컴포넌트 이름 규칙: `카테고리/컴포넌트` (예: `Button/Button`), 내부 부품은 `카테고리/Resource/...`.
- 대부분 컴포넌트에 개발 상태 배지(`개발 상태`)와 `montage.wanted.co.kr` 문서 링크가 붙어 있음.

---

## 1. Theme

### 1.1 Logo
> 원티드 브랜드의 로고를 표시하는 용도로 사용되며, 브랜드 정체성을 정확하게 전달하기 위해 정해진 가이드라인을 따릅니다.

#### Logo › Wanted › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Logo/Wanted/Logo Circle** | 1 | `-`: Null | `16215:13490` |
| **Logo/Wanted/Logo Horizontal** | 3 | `Color`: Normal, White, Black | `16215:13493` |
| **Logo/Wanted/Logo Vertical** | 3 | `Color`: Normal, White, Black | `16215:13506` |
| **(Slot) Logo/Wanted/Resource** | 1 | 교체 가능 옵션: `Ratio` | `16215:13515` |

#### Logo › Partnership › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Logo/Wanted Partnership/Wanted Partnership** | 1 | `-`: Null | `16215:13536` |
| **(Slot) Logo/Wanted Partnership/Resource** | 2 | 교체 가능 옵션: `Divider`, `Custom` | `16215:13543` |

#### Logo › Wanted space
> 복잡한 인사관리를 한 번에 처리할 수 있는 솔루션. 원티드 스페이스의 로고 사용 원칙은 아래와 같습니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Logo/Wanted Space/Logo Circle** | 1 | `-`: Null | `16215:13556` |
| **Logo/Wanted Space/Logo Horizontal** | 6 | `Variant`: Normal, Short<br>`Color`: Normal, White, Black | `16215:13559` |
| **Logo/Wanted Space/Logo Vertical** | 3 | `Color`: Normal, White, Black | `16215:13572` |

#### Logo › Wanted gigs
> 업계 최고의 IT 프리랜서 외주 플랫폼.  원티드 긱스의 로고 사용 원칙은 아래와 같습니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Logo/Wanted Gigs/Logo Circle** | 1 | `-`: Null | `16215:13585` |
| **Logo/Wanted Gigs/Logo Horizontal** | 6 | `Variant`: Normal, Short<br>`Color`: Normal, White, Black | `16215:13588` |
| **Logo/Wanted Gigs/Logo Vertical** | 3 | `Color`: Normal, White, Black | `16215:13601` |

#### Logo › Etc › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Logo/Wanted Sub Services/Wanted OneID** | 2 | `Language`: Korean, English | `16215:13653` |
| **Logo/Wanted Sub Services/원티드 채용 솔루션** | 1 | `-`: Null | `16215:13658` |
| **Logo/Wanted Sub Services/원티드 기업 서비스** | 1 | `-`: Null | `16215:13661` |
| **Logo/Wanted Sub Services/원티드 AI 면접코칭** | 1 | `-`: Null | `16215:13667` |
| **Logo/Wanted Sub Services/원티드 커리어 조회** | 1 | `-`: Null | `16215:13671` |
| **Logo/Wanted Sub Services/Wanted LaaS** | 1 | `-`: Null | `16215:13675` |
| **Logo/Wanted Sub Services/Wanted Agent** | 2 | `Variant`: Normal, Short | `16215:13678` |
| **(Slot) Logo/Wanted Sub Services/Resource** | 1 | 교체 가능 옵션: `Beta` | `16215:13688` |

### 1.2 Icon
> 아이콘은 직관적인 기호를 통해 개념을 빠르게 전달합니다. 복잡한 정보를 한눈에 이해할 수 있도록 도와주며, 사용자의 경험을 더욱 효율적으로 만듭니다.

`Icons/Icons`(단일 아이콘 슬롯) / `Icons/Icons Responsive`(Size: XSmall~XLarge)를 통해 아래 아이콘들을 교체해 사용합니다.

#### Icon › Normal (단색 아이콘) — 206개 컴포넌트 / 324 variants

| 컴포넌트 | `Name` 토큰 | variants |
| --- | --- | --- |
| !Blank | `blank` | 1 |
| Chevron Double Left | `chevronDoubleLeft`, `chevronDoubleLeftThick`, `chevronDoubleLeftSmall`, `chevronDoubleLeftThickSmall` | 4 |
| Chevron Double Right | `chevronDoubleRight`, `chevronDoubleRightThick`, `chevronDoubleRightSmall`, `chevronDoubleRightThickSmall` | 4 |
| Chevron Down | `chevronDown`, `chevronDownThick`, `chevronDownSmall`, `chevronDownThickSmall` | 4 |
| Chevron Up | `chevronUp`, `chevronUpThick`, `chevronUpSmall`, `chevronUpThickSmall` | 4 |
| Chevron Left | `chevronLeft`, `chevronLeftThick`, `chevronLeftTight`, `chevronLeftTightThick`, `chevronLeftSmall`, `chevronLeftThickSmall`, `chevronLeftTightSmall`, `chevronLeftTightThickSmall` | 8 |
| Chevron Right | `chevronRight`, `chevronRightThick`, `chevronRightTight`, `chevronRightTightThick`, `chevronRightSmall`, `chevronRightThickSmall`, `chevronRightTightSmall`, `chevronRightTightThickSmall` | 8 |
| Align Center | `alignCenter` | 1 |
| Align Justify | `alignJustify` | 1 |
| Align Left | `alignLeft` | 1 |
| Align Right | `alignRight` | 1 |
| Android | `android` | 1 |
| Apps | `apps` | 1 |
| Arrow Turn Down Left | `arrowTurnDownLeft` | 1 |
| Arrow Turn Down Right | `arrowTurnDownRight` | 1 |
| Attachment | `attachment` | 1 |
| Bell Plus | `bellPlus` | 1 |
| Bold | `bold` | 1 |
| Bulb | `bulb` | 1 |
| Calendar | `calendar` | 1 |
| Caret Down | `caretDown` | 1 |
| Caret Up | `caretUp` | 1 |
| Certificate | `certificate` | 1 |
| Change | `change` | 1 |
| Chat | `chat` | 1 |
| Circle Block | `circleBlock` | 1 |
| Circle Dot | `circleDot` | 1 |
| Circle Point | `circlePoint` | 1 |
| Code | `code` | 1 |
| Column | `column` | 1 |
| Copy | `copy` | 1 |
| Dot | `dot` | 1 |
| Download | `download` | 1 |
| Exclamation | `exclamation` | 1 |
| External Link | `externalLink` | 1 |
| Flip Backward | `flipBackward` | 1 |
| Full | `full` | 1 |
| Handle | `handle` | 1 |
| Handle Desktop | `handleDesktop` | 1 |
| History | `history` | 1 |
| Hourglass | `hourglass` | 1 |
| Image | `image` | 1 |
| Inbox | `inbox` | 1 |
| Keyboard | `keyboard` | 1 |
| Link | `link` | 1 |
| List | `list` | 1 |
| List Category | `listCategory` | 1 |
| List Ordered | `listOrdered` | 1 |
| Logo Apple | `logoApple` | 1 |
| Logo Facebook | `logoFacebook` | 1 |
| Logo Google Play | `logoGooglePlay` | 1 |
| Logo Instagram | `logoInstagram` | 1 |
| Logo Kakao | `logoKakao` | 1 |
| Logo LinkedIn | `logoLinkedIn` | 1 |
| Logo Naver Blog | `logoNaverBlog` | 1 |
| Logo YouTube | `logoYoutube` | 1 |
| Logo Microsoft | `logoMicrosoft` | 1 |
| Logo X | `logoX` | 1 |
| Logo Brunch | `logoBrunch` | 1 |
| Magic Wand | `magicWand` | 1 |
| Mail | `mail` | 1 |
| Mail Open | `mailOpen` | 1 |
| Medal | `medal` | 1 |
| Moon | `moon` | 1 |
| More Horizontal | `moreHorizontal` | 1 |
| Pause | `pause` | 1 |
| Play | `play` | 1 |
| Printer | `printer` | 1 |
| Question | `question` | 1 |
| Quote | `quote` | 1 |
| Refresh | `refresh` | 1 |
| Reset | `reset` | 1 |
| Setting | `setting` | 1 |
| Share | `share` | 1 |
| Share iOS | `shareIos` | 1 |
| Sparkle | `sparkle` | 1 |
| Square Caret | `squareCaret` | 1 |
| Square Check | `squareCheck` | 1 |
| Square Han | `squareHan` | 1 |
| Square Hangul | `squareHangul` | 1 |
| Square Kana | `squareKana` | 1 |
| Square More | `squareMore` | 1 |
| Strikethrough | `strikethrough` | 1 |
| Sun | `sun` | 1 |
| Tag | `tag` | 1 |
| Text Format | `textFormat` | 1 |
| Text Variable | `textVariable` | 1 |
| Thumbnail | `thumbnail` | 1 |
| Trash | `trash` | 1 |
| Tune | `tune` | 1 |
| Underline | `underline` | 1 |
| Upload | `upload` | 1 |
| Write | `write` | 1 |
| Logout | `logout` | 1 |
| Login | `login` | 1 |
| Video | `video` | 1 |
| Presentation | `presentation` | 1 |
| Instance | `instance` | 1 |
| Music Microphone | `musicMicrophone` | 1 |
| Calendar Person | `calendarPerson` | 1 |
| Webinar | `webinar` | 1 |
| Square Play | `squarePlay` | 1 |
| Document Search | `documentSearch` | 1 |
| Left Side | `leftSide` | 1 |
| Deep Search | `deepSearch` | 1 |
| Ai Review | `aiReview` | 1 |
| Agent Search | `aiReview` | 1 |
| Storage | `storage` | 1 |
| Agent | `agent` | 1 |
| Whole Word | `wholeWord` | 1 |
| Regex | `regex` | 1 |
| Replace | `replace` | 1 |
| Replace All | `replaceAll` | 1 |
| Telescope | `telescope` | 1 |
| Arrow Left | `arrowLeft`, `arrowLeftThick` | 2 |
| Arrow Right | `arrowRight`, `arrowRightThick` | 2 |
| Arrow Down | `arrowDown`, `arrowDownThick` | 2 |
| Arrow Up | `arrowUp`, `arrowUpThick` | 2 |
| Arrow Up Right | `arrowUpRight`, `arrowUpRightThick` | 2 |
| Circle Up Right | `circleUpRight`, `circleUpRightFill` | 2 |
| Bell | `bell`, `bellFill` | 2 |
| Book | `book`, `bookFill` | 2 |
| Bookmark | `bookmark`, `bookmarkFill` | 2 |
| Bubble | `bubble`, `bubbleFill` | 2 |
| Bubble Plus | `bubblePlus`, `bubblePlusFill` | 2 |
| Business Bag | `businessBag`, `businessBagFill` | 2 |
| Camera | `camera`, `cameraFill` | 2 |
| Check | `check`, `checkThick` | 2 |
| Circle | `circle`, `circleFill` | 2 |
| Circle Check | `circleCheck`, `circleCheckFill` | 2 |
| Circle Close | `circleClose`, `circleCloseFill` | 2 |
| Circle Exclamation | `circleExclamation`, `circleExclamationFill` | 2 |
| Circle Info | `circleInfo`, `circleInfoFill` | 2 |
| Circle Plus | `circlePlus`, `circlePlusFill` | 2 |
| Circle Question | `circleQuestion`, `circleQuestionFill` | 2 |
| Clock | `clock`, `clockFill` | 2 |
| Close | `close`, `closeThick` | 2 |
| Coffee | `coffee`, `coffeeFill` | 2 |
| Coins | `coins`, `coinsFill` | 2 |
| Company | `company`, `companyFill` | 2 |
| Company Check | `companyCheck`, `companyCheckFill` | 2 |
| Company Plus | `companyPlus`, `companyPlusFill` | 2 |
| Compass | `compass`, `compassFill` | 2 |
| Crown | `crown`, `crownFill` | 2 |
| Desktop | `desktop`, `desktopFill` | 2 |
| Diamond | `diamond`, `diamondFill` | 2 |
| Dislike | `dislike`, `dislikeFill` | 2 |
| Document | `document`, `documentFill` | 2 |
| Document Person | `documentPerson`, `documentPersonFill` | 2 |
| Document Text | `documentText`, `documentTextFill` | 2 |
| Eye | `eye`, `eyeFill` | 2 |
| Eye Slash | `eyeSlash`, `eyeSlashFill` | 2 |
| Face Smile | `faceSmile`, `faceSmileFill` | 2 |
| Filter | `filter`, `filterFill` | 2 |
| Fire | `fire`, `fireFill` | 2 |
| Folder | `folder`, `folderFill` | 2 |
| Folder Job | `folderJob`, `folderJobFill` | 2 |
| Folder Star | `folderStar`, `folderStarFill` | 2 |
| Graduation | `graduation`, `graduationFill` | 2 |
| Heart | `heart`, `heartFill` | 2 |
| Heart in Heart | `heartInHeart`, `heartInHeartFill` | 2 |
| Home | `home`, `homeFill` | 2 |
| Like | `like`, `likeFill` | 2 |
| Line Horizontal | `lineHorizontal`, `lineHorizontalThick` | 2 |
| Location | `location`, `locationFill` | 2 |
| Lock | `lock`, `lockFill` | 2 |
| Lock Open | `lockOpen`, `lockOpenFill` | 2 |
| Megaphone | `megaphone`, `megaphoneFill` | 2 |
| Menu | `menu`, `menuThick` | 2 |
| Message | `message`, `messageFill` | 2 |
| Microphone | `microphone`, `microphoneFill` | 2 |
| Microphone Slash | `microphoneSlash`, `microphoneSlashFill` | 2 |
| Minus | `minus`, `minusThick` | 2 |
| Mobile | `mobile`, `mobileFill` | 2 |
| Pencil | `pencil`, `pencilFill` | 2 |
| Person | `person`, `personFill` | 2 |
| Person Plus | `personPlus`, `personPlusFill` | 2 |
| Persons | `persons`, `personsFill` | 2 |
| Phone | `phone`, `phoneFill` | 2 |
| Pin | `pin`, `pinFill` | 2 |
| Plus | `plus`, `plusThick` | 2 |
| Search | `search`, `searchThick` | 2 |
| Send | `send`, `sendFill` | 2 |
| Square | `square`, `squareFill` | 2 |
| Square Plus | `squarePlus`, `squarePlusFill` | 2 |
| Star | `star`, `starFill` | 2 |
| Template | `template`, `templateFill` | 2 |
| Thunder | `thunder`, `thunderFill` | 2 |
| Triangle | `triangle`, `triangleFill` | 2 |
| Triangle Exclamation | `triangleExclamation`, `triangleExclamationFill` | 2 |
| Trophy | `trophy`, `trophyFill` | 2 |
| Umbrella | `umbrella`, `umbrellaFill` | 2 |
| Verified Check | `verifiedCheck`, `verifiedCheckFill` | 2 |
| Verified Star | `verifiedStar`, `verifiedStarFill` | 2 |
| More Vertical | `moreVertical`, `moreVerticalTight` | 2 |
| Sparkle | `sparkle`, `sparkleFill` | 2 |
| Component | `component`, `componentFill` | 2 |
| Ticket | `ticket`, `ticketFill` | 2 |
| Tag | `tag`, `tagFill` | 2 |
| Flag | `flag`, `flagFill` | 2 |
| Globe | `globe`, `globeFill` | 2 |
| Palette | `palette`, `paletteFill` | 2 |
| Utility | `utility`, `utilityFill` | 2 |
| Square Latin | `squareLatin`, `squareLatinFill` | 2 |
| Passport | `passport`, `passportFill` | 2 |
| Zep Fast | `zepFast`, `zepFastFill` | 2 |

#### Icon › Color (고정색 / 브랜드 로고 아이콘) — 10개 컴포넌트 / 10 variants

| 컴포넌트 | `Name` 토큰 | variants |
| --- | --- | --- |
| !Blank | `blank` | 1 |
| Logo Google | `logoGoogle` | 1 |
| Logo Apple | `logoApple` | 1 |
| Logo Facebook | `logoFacebook` | 1 |
| Logo Google Play | `logoGooglePlay` | 1 |
| Logo Instagram | `logoInstagram` | 1 |
| Logo Kakao | `logoKakao` | 1 |
| Logo LinkedIn | `logoLinkedIn` | 1 |
| Logo Naver Blog | `logoNaverBlog` | 1 |
| Logo YouTube | `logoYoutube` | 1 |

#### Icon › Icon — 5개 컴포넌트 / 5 variants

| 컴포넌트 | `Name` 토큰 | variants |
| --- | --- | --- |
| Career | `navigationCareer` | 1 |
| Recruit | `navigationRecruit` | 1 |
| Social | `navigationSocial` | 1 |
| My Page | `navigationMypage` | 1 |
| Menu | `navigationMenu` | 1 |

---

## 2. Element
> 디자인 시스템을 활용하는 데 필요한 기본 요소들입니다.

### 2.1 Basic — Ratio
> 요소를 같은 비율로 표시할 때 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Ratio/Vertical** | 4 | `Ratio`: 1:1, 3:4, 2:3, 1:2 | `16215:17327` |
| **Ratio/Horizontal** | 17 | `Aspect Ratio`: 1:1, 5:4, 4:3, 3:2, 16:10, 1.618:1, 16:9, 2:1, 21:9, 4:5, 3:4, 2:3, 10:16, 1:1.618, 9:16, 1:2, 9:21 | `16215:17391` |

- Vertical: 세로 크기 기준 동일 비율. Horizontal: 가로 크기 기준 동일 비율.
- 사용법: 부모를 Auto Layout으로 만들고, 가로 Hug / 세로 Fill.

### 2.2 Spacing — Safe Area
> 플랫폼별 필요 여백을 구성할 때 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Safe Area/Status** | 3 | `Platform`: iOS (44), Android (36), Web (0) | `16215:17284` |
| **Safe Area/Bottom** | 3 | `Platform`: iOS (34), Android (14), Web (0) | `16215:17296` |

### 2.3 Decorate — Gradient
> 그라디언트를 표시할 때 사용됩니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Gradient/Solid** | 4 | `Direction`: Top, Right, Bottom, Left · customize: 색/투명도 | `16215:17121` |
| **Gradient/Multiple** | 4 | `Direction`: Top, Right, Bottom, Left · customize: 색/투명도 | `16215:17156` |
| **Gradient/Mask** | 1 | `-`: Null · customize: 크기 | `16215:17189` |
| **Gradient/Resource/Mask/Size** | 5 | `Size`: XSmall, Small, Medium, Large, XLarge | `16215:17196` |
| **Gradient/Resource/Mask/Base** | 1 | – | `16215:17207` |

- Solid: 단색 → 투명. Multiple: 두 색 그라디언트. Mask: 요소에 마스크로 경계 처리.
- 개발 구현: `mask-image` + `gradient-mask`, Gradient Ease `0.25, 0.1, 0.25, 1`.

### 2.4 Decorate — Interaction
> 투명도를 규칙적인 수준으로 표현합니다. 요소 속 가장 위 레이어에 올려 사용.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Interaction/Normal** | 4 | `State`: Normal, Hovered, Focused, Pressed | `16215:17256` |
| **Interaction/Light** | 4 | `State`: Normal, Hovered, Focused, Pressed | `16215:17261` |
| **Interaction/Strong** | 4 | `State`: Normal, Hovered, Focused, Pressed | `16215:17266` |

- Light = Normal 값 × 0.75, Strong = Normal 값 × 1.5 (파일 내 개발 코멘트).

---

## 3. Component

#### Presentation › Tooltip › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Tooltip/Tooltip** | 8 | `Size`: Medium, Small<br>`Position`: Bottom, Top, Left, Right | `16764:137783` |
| **Tooltip/Resource/Medium/Arrow/Vertical** | 3 | `Align`: Left, Center, Right | `16764:137868` |
| **Tooltip/Resource/Medium/Arrow/Horizontal** | 3 | `Align`: Top, Center, Bottom | `16764:137876` |
| **Tooltip/Resource/Medium/Arrow** | 4 | `Position`: Bottom, Top, Left, Right | `16764:137884` |
| **Tooltip/Resource/Small/Arrow/Vertical** | 3 | `Align`: Left, Center, Right | `16764:137907` |
| **Tooltip/Resource/Small/Arrow/Horizontal** | 3 | `Align`: Top, Center, Bottom | `16764:137915` |
| **Tooltip/Resource/Small/Arrow** | 4 | `Position`: Bottom, Top, Left, Right | `16764:137923` |

#### Presentation › Menu
> 사용자가 선택할 수 있는 여러 옵션이나 기능을 나열한  인터페이스 요소입니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Menu/Menu** | 6 | `Variant`: Normal, Radio, Checkbox<br>`Cell Padding`: 8px, 12px | `16215:18469` |
| **Menu/Resource/Item/Cell** | 48 | `Variant`: Normal, Checkbox, Radio<br>`Vertical Padding`: 12px, 8px<br>`Active`: False, True<br>`Caption`: False, True<br>`Disable`: False, True | `16215:18569` |
| **(Slot) Menu/Resource/Item** | 1 | 교체 가능 옵션: `Title` | `16215:18666` |
| **Menu/Resource/Action Area** | 1 | `-`: Null | `16215:18671` |
| **(Slot) Menu/Resource/Action Area/Leading Content** | 5 | 교체 가능 옵션: `Button`, `Badge`, `Icon Button`, `Icon`, `Checkbox` | `16215:18676` |
| **(Slot) Menu/Resource/Action Area/Trailing Content** | 3 | 교체 가능 옵션: `Button`, `Badge`, `Icon Button` | `16215:18687` |

#### Feedback › Toast
> 화면에 잠시 나타났다 사라지는 짧은 알림 메시지로,  사용자가 수행한 작업에 대한 피드백을 제공합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Toast/Toast** | 4 | `Variant`: Normal, Positive, Cautionary, Negative | `16215:19485` |

#### Feedback › Snackbar
> 사용자가 수행한 작업에 대한 피드백을 제공합니다.  추가적인 조치를 취할 수 있는 버튼이 포함되어 있습니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Snackbar/Snackbar** | 1 | `Variant`: Normal | `16215:19587` |

#### Feedback › Alert › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Alert/Alert** | 3 | `Platform`: iOS, Android, Web | `16215:20106` |
| **Alert/Resource/Dialog** | 2 | `Platform`: Web, Android | `16215:20118` |
| **Alert/Resource/Action** | 3 | `Variant`: Normal, Assistive, Negative | `16215:20141` |

#### Navigation › Tab › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Tab/Tab** | 12 | `Resize`: Hug, Fill<br>`Size`: Large, Medium, Small<br>`Horizontal Padding`: False, True | `16215:21806` |
| **Tab/Resource/Tab** | 4 | `Active`: False, True<br>`Disabled`: False, True | `16215:22000` |

#### Navigation › Category › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Category/Category** | 16 | `Variant`: Normal, Alternative<br>`Size`: Medium, Small, Large, XLarge<br>`Horizontal Padding`: False, True | `16215:22127` |
| **Category/Resource/Chip/Normal/XSmall** | 2 | `Active`: False, True | `16215:22523` |
| **Category/Resource/Chip/Normal/Small** | 2 | `Active`: False, True | `16215:22548` |
| **Category/Resource/Chip/Normal/Normal** | 2 | `Active`: False, True | `16215:22573` |
| **Category/Resource/Chip/Normal/Large** | 2 | `Active`: False, True | `16215:22598` |
| **Category/Resource/Chip/Alternative/XSmall** | 2 | `Active`: False, True | `16215:22624` |
| **Category/Resource/Chip/Alternative/Small** | 2 | `Active`: False, True | `16215:22650` |
| **Category/Resource/Chip/Alternative/Normal** | 2 | `Active`: False, True | `16215:22676` |
| **Category/Resource/Chip/Alternative/Large** | 2 | `Active`: False, True | `16215:22702` |

#### Navigation › Page Indicator › Counter
> 페이지 번호를 숫자 형태로 표시하는  페이지네이션 방식입니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Page Indicator/Counter** | 4 | `Size`: Medium, Small<br>`Alternative`: False, True | `16215:22864` |

#### Navigation › Pagination › Dot
> 페이지를 작은 점(dot) 형태로 표시하여  사용자가 현재 페이지와 다른 페이지로 쉽게 이동할 수 있도록 돕습니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Pagination/Dots** | 4 | `Variant`: Normal, White<br>`Size`: Medium, Small | `16215:22762` |
| **Page Indicator/Resource/Dot/Normal/Adaptive** | 2 | `Active`: True, False | `16215:22806` |
| **Page Indicator/Resource/Dot/Normal/White** | 2 | `Active`: True, False | `16215:22813` |
| **Pagination/Resource/Dot/Small/Adaptive** | 2 | `Active`: True, False | `16215:22821` |
| **Pagination/Resource/Dot/Small/White** | 2 | `Active`: True, False | `16215:22828` |

#### Navigation › Pagination › Navigation
> 사용자 인터페이스에서 사용자가 다른 페이지나 섹션으로 이동할 수 있도록 돕는 요소입니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Pagination/Navigation** | 3 | `Variant`: Extended, Compact, Minimize | `16215:22953` |
| **Pagination/Resource/Navigation/Page** | 2 | `Acive`: False, True | `16215:23040` |
| **Pagination/Resource/Navigation/Button** | 2 | `State`: Inactive, Active | `16215:23045` |
| **(Slot) Pagination/Resource/Navigation/Content** | 2 | 교체 가능 옵션: `Navgation`, `Limit` | `16215:23050` |

#### Loading › Wanted
> 원티드의 기본 로고 타입으로,  정해진 가이드라인에 따라 크기와 색상을 조정하여 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Circular/Wanted** | 2 | `Animate`: False, True | `16215:24902` |

#### Loading › Circular
> 로드 시간이 적은 일반적인 상황에서 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Circular/Circular** | 2 | `Animate`: False, True | `16215:24960` |

#### Loading › Skeleton › Text
> 텍스트 자리를 일시적으로 표시할 때 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Skeleton/Text** | 24 | `Color`: Normal, White<br>`Length`: 100%, 75%, 50%, 25%<br>`Align`: Leading, Center, Trailing | `16215:25039` |

#### Loading › Skeleton › Rectangle
> 네모난 모양을 가진 콘텐츠를 대체하여 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Skeleton/Rectangle** | 2 | `Color`: Normal, White | `16215:25125` |

#### Loading › Skeleton › Circle
> 동그란 모양을 가진 콘텐츠를 대체하여 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Skeleton/Circle** | 2 | `Color`: Normal, White | `16215:25142` |

#### Content › Icon
> 아이콘은 직관적인 기호를 통해 개념을 빠르게 전달합니다. 복잡한 정보를 한눈에 이해할 수 있도록 도와주며, 사용자의 경험을 더욱 효율적으로 만듭니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Icons/Icons** | 1 | `-`: Null | `16215:25199` |
| **Icons/Icons Responsive** | 5 | `Size`: Xlarge, Large, Medium, Small, Xsmall | `16215:25203` |

#### Content › Content Badge
> 특정 콘텐츠의 상태나 속성을 시각적으로 강조하기 위해 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Content Badge/Content Badge** | 12 | `Variant`: Solid, Outlined<br>`Size`: Small, XSmall, Medium<br>`Color`: Neutral, Accent | `16215:25365` |

#### Content › Thumbnail › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Thumbnail/Thumbnail** | 2 | `Radius`: False, True | `16215:25523` |
| **(Slot) Thumbnail/Resource/Overlay** | 2 | 교체 가능 옵션: `Custom`, `Playtime` | `16215:25538` |

#### Content › Avatar › Person
> 사람용 아바타로 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Avatar/Avatar** | 30 | `Variant`: Person, Company, Academy<br>`Size`: Small, XSmall, Medium, Large, XLarge<br>`Placeholder`: False, True | `16215:25725` |
| **Avatar/Resource/Image/Person** | 3 | `💎 Variant`: Default, Official, Deactivate | `16215:26029` |
| **Avatar/Resource/Image/Company** | 2 | `💎 Variant`: Default, 원티드 | `16215:26062` |
| **Avatar/Resource/Image/Academy** | 1 | `💎 Variant`: Default | `16215:26076` |
| **Avatar/Resource/Placeholder/Person** | 1 | `-`: Null | `16215:26089` |
| **Avatar/Resource/Placeholder/Company** | 1 | `-`: Null | `16215:26097` |
| **Avatar/Resource/Placeholder/Academy** | 1 | `-`: Null | `16215:26105` |

#### Content › Avatar › Avatar Group
> 그룹화된 다수의 아바타를 표시할 때 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Avatar/Avatar Group** | 6 | `Variant`: Person, Company, Academy<br>`Size`: XSmall, Small | `16215:26148` |
| **(Slot) Avatar/Resource/Avatar Group/Trailing Content** | 3 | 교체 가능 옵션: `Text Button`, `Text`, `Custom` | `16215:26205` |

#### Content › List Cell › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **List Cell/List Cell** | 128 | `Vertical Padding`: Medium, Large, Small, None<br>`Vertical Align`: Top, Center<br>`Fill Width`: False, True<br>`Text Ellipsis`: False, True<br>`Selected`: False, True<br>`Disable`: False, True | `16215:26404` |
| **(Slot) List Cell/Resource/Leading Content** | 6 | 교체 가능 옵션: `Icon`, `Radio`, `Checkbox`, `Avatar`, `Large Icon`, `Thumbnail` | `16215:28730` |
| **(Slot) Cell/Resource/Trailing Content** | 7 | 교체 가능 옵션: `Value`, `Icon Button`, `Icon`, `Text Button`, `Checkbox`, `Badge`, `Switch` | `16215:28744` |

#### Content › Card
> 다양한 정보를 묶어 관심 있는 항목을 빠르게 선택할 수 있도록 돕습니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Card/Card** | 4 | `Platform`: Desktop, Mobile<br>`Skeleton`: False, True | `16215:29264` |
| **Card/Resource/Normal/Save** | 2 | `Save`: False, True | `16215:29330` |
| **(Slot) Card/Resource/Normal/Top Content** | 2 | 교체 가능 옵션: `Custom`, `Content Badge` | `16215:29335` |

#### Content › Card › List Card
> 표시할 양이 많은 정보를 묶어 표시할 때 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Card/List Card** | 4 | `Platform`: Desktop, Mobile<br>`Skeleton`: False, True | `16215:29433` |
| **(Slot) Card/Resource/List/Leading Content** | 2 | 교체 가능 옵션: `Custom`, `Checkbox` | `16215:29498` |
| **(Slot) Card/Resource/List/Trailing Content** | 2 | 교체 가능 옵션: `Custom`, `Chevron` | `16215:29503` |
| **Card/Resource/List/Trailing Content/Save** | 2 | `Save`: False, True | `16215:29508` |

#### Selection and Input › Textinput › Textfield
> 길지 않은 텍스트를 입력할 때 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Textinput/Textfield** | 26 | `Status`: Normal, Positive, Negative<br>`Active`: False, True<br>`Focus`: False, True<br>`Disable`: False, True<br>`Trailing Button`: False, True | `16215:31385` |
| **Textinput/Resource/Textfield/Button** | 3 | `Variant`: Normal, Assistive<br>`Disable`: False, True | `16215:32904` |
| **Textinput/Resource/Textfield/Trailing Content** | 6 | `Variant`: Custom, Icon, Text, Timer, Badge, Icon Button | `16215:32952` |

#### Selection and Input › Textinput › Textarea
> 긴 텍스트를 입력할 때 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Textinput/Textarea** | 30 | `Status`: Normal, Negative<br>`Resize`: Normal, Limit, Fixed<br>`Active`: False, True<br>`Focus`: False, True<br>`Disable`: False, True | `16215:32165` |
| **Textinput/Resource/Textarea/Leading Content** | 5 | `Variant`: Character Counter, Button, Normal Icon Button, Icon, Badge | `16215:32867` |
| **Textinput/Resource/Textarea/Trailing Content** | 6 | `Variant`: Character Counter, Button, Primary Icon Button, Normal Icon Button, Icon, Badge | `16215:32883` |

#### Selection and Input › Textinput
> 사용자가 텍스트 데이터를 입력하거나 편집할 수 있는 영역입니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Textinput/Resource/Interaction** | 2 | `Focus`: False, True | `16215:32937` |
| **Textinput/Resource/Background** | 2 | `Platform`: Web/iOS, Android | `16712:134095` |

#### Selection and Input › Select › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Select/Select** | 30 | `Render`: Text, Chip<br>`Negative`: False, True<br>`Active`: False, True<br>`Focus`: False, True<br>`Disable`: False, True<br>`Overflow`: False, True | `16215:33116` |
| **Select/Resource/Leading Content** | 3 | `Variant`: Custom, Icon, Icon Button | `16215:33707` |
| **Select/Resource/Chip** | 3 | `State`: Normal, Negative<br>`Disable`: False, True | `16215:33715` |
| **Select/Resource/Background** | 2 | `Platform`: Web/iOS, Android | `16726:148811` |

#### Selection and Input › Control › Checkbox
> Input 영역 안에서,  사용자가 여러 항목 중에서 하나 또는 여러 개를 선택할 수 있도록 돕습니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Control/Checkbox** | 48 | `Size`: Medium, Small<br>`State`: Unchecked, Checked, Indeterminate<br>`Tight`: False, True<br>`Bold`: False, True<br>`Disable`: False, True | `16215:33897` |
| **Checkbox/Resource/Control** | 24 | `Size`: Normal, Small<br>`State`: Unchecked, Checked, Indeterminate<br>`Tight`: False, True<br>`Disable`: False, True | `16215:34459` |

#### Selection and Input › Control › Radio
> Input 영역 안에서,  사용자가 여러 옵션 중에서 하나만 선택할 수 있도록 돕습니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Control/Radio** | 16 | `Size`: Medium, Small<br>`State`: Unchecked, Checked<br>`Tight`: False, True<br>`Disable`: False, True | `16215:34160` |
| **Radio/Resource/Control** | 16 | `Size`: Medium, Small<br>`State`: Unchecked, Checked<br>`Tight`: False, True<br>`Disable`: False, True | `16215:34773` |

#### Selection and Input › Control › Check Mark
> Input 영역 안에서,  사용자가 특정 작업을 완료하거나 선택했음을 명확히 알립니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Control/Check Mark** | 16 | `Size`: Medium, Small<br>`State`: Unchecked, Checked<br>`Tight`: False, True<br>`Disable`: False, True | `16215:34298` |
| **Check Mark/Resource/Control** | 16 | `Size`: Normal, Small<br>`State`: Unchecked, Checked<br>`Tight`: False, True<br>`Disable`: False, True | `16215:34630` |

#### Selection and Input › Control › Switch
> 위치 이동을 통해 두 가지 상태(예: 켜짐/꺼짐) 간 전환을 제공합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Switch/Switch** | 16 | `Platform`: Normal, iOS<br>`Size`: Medium, Small<br>`Active`: False, True<br>`Disable`: False, True | `16215:34983` |
| **Switch/Resource/Switch** | 8 | `Size`: Medium, Small<br>`Active`: False, True<br>`Disable`: False, True | `16215:35019` |

#### Selection and Input › Segmented Control › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Segmented Control/Segmented Control** | 12 | `Variant`: Solid, Outlined<br>`Size`: Large, Medium, Small<br>`Icon`: False, True | `16215:35115` |
| **Segmented Control/Resource/Knob** | 2 | `Active`: True, False | `16215:35221` |

#### Selection and Input › Framed Style › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Framed Style/Framed Style** | 6 | `Selected`: False, True<br>`Disabled`: False, True<br>`Status`: Normal, Negative | `16736:173366` |
| **Framed Style/Resource/Selected** | 1 | `-`: Null | `16736:173415` |
| **Framed Style/Resource/Frame** | 1 | `-`: Null | `16920:81581` |
| **Framed Style/Resource/Slot** | 3 | `Type`: Custom, Checkbox, Radio | `16736:173419` |

#### Action › Action Area › Bottom
> 액션 영역은 하단 배치를 기본으로 가지고 있습니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Action Area/Action Area** | 2 | `Extra`: False, True | `16215:35682` |
| **Action Area/Resource/Actions** | 4 | `Variant`: Strong, Neutral, Compact (Web Only), Cancel | `16215:35697` |
| **Action Area/Resource/Extra/Preset** | 5 | `Variant`: Custom, Summary, Information, Checkbox, Chip | `16215:35758` |
| **Action Area/Resource/Compact/Preset** | 6 | `Variant`: Custom, Summary, Information, Checkbox, Chip, Button | `16215:35782` |

#### Action › Button
> 사용자가 원하는 동작을 수행할 수 있도록 돕습니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Button/Button** | 48 | `Variant`: Solid, Outlined<br>`Color`: Primary, Assistive<br>`Size`: Large, Medium, Small<br>`Icon Only`: False, True<br>`Disable`: False, True | `16215:37602` |

#### Action › Text Button
> 배경색이나 테두리가 없는 버튼으로, 텍스트만으로 구성됩니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Button/Text** | 8 | `Color`: Primary, Assistive<br>`Size`: Medium, Small<br>`Disable`: False, True | `16693:156503` |

#### Action › Icon Button › Normal
> 아이콘은 기본적으로 단색으로 사용됩니다.  명확한 의미 전달을 위해 대비가 충분한 색상을 선택할 수 있습니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Button/Icon/Normal** | 2 | `Disable`: False, True | `16215:38424` |

#### Action › Icon Button › Background
> 버튼 아래 다른 객체와의 구분이 필요할 때 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Button/Icon/Background** | 4 | `Alternative`: False, True<br>`Disable`: False, True | `16215:41807` |

#### Action › Icon Button › Outlined
> 외곽 라인이 있는 형태로, 다른 요소들과의 구분을 명확하게 만듭니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Button/Icon/Outlined** | 6 | `Size`: Medium, Small, Custom<br>`Disable`: False, True | `16215:41871` |

#### Action › Icon Button › Solid
> 아이콘을 통해 강조되어야 할 주요 액션에 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Button/Icon/Solid** | 6 | `Size`: Medium, Small, Custom<br>`Disable`: False, True | `16215:41931` |

#### Action › Chip › Resource

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Chip/Chip** | 24 | `Size`: Large, Medium, Small, XSmall<br>`Variant`: Outlined, Solid<br>`Disable`: True, False<br>`Active`: False, True | `16215:42078` |
| **(Slot) Chip/Resource/Content** | 1 | 교체 가능 옵션: `Image` | `16215:42357` |

#### Action › Toggle Icon
> 단일 영역에서 두 가지 상태(예: 켜짐/꺼짐) 간 전환을 제공합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Control/Toggle Icon** | 2 | `Active`: False, True | `16215:34872` |

#### Layout › Essential
> 오토레이아웃을 사용하지 않고  Status Bar와 Home Bar를 표시할 때 사용합니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Essential/Essential** | 2 | `Platform`: iOS, Android | `16215:43056` |

#### Layout › Divider
> 디자인 요소와 정보를 구분하는 데 사용합니다.  이를 통해 각 요소의 디자인 가독성이 향상됩니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **Divider/Divider** | 3 | `Variant`: Normal, Thick<br>`Vertical`: False, True | `16215:43086` |

---

## 4. Resource (문서 제작용 내부 애셋)
> 라이브러리에 쓰이는 애셋입니다. 필요에 따라 재사용하거나 수정하여 효율적으로 작업을 진행할 수 있도록 돕습니다.

| 컴포넌트 | 변형 수 | Variant Properties | Node ID |
| --- | --- | --- | --- |
| **_Badge/Status** | 2 | `Available`: False, True — 컴포넌트 제작 상황 표시 | `16215:43108` |
| **_Badge/Value** | 2 | `Variant`: Normal, Customize — 속성 값 표시 | `16215:43127` |
| **Inspect/Measure** | 6 | `Variant`: Horizontal, Vertical<br>`Size`: Normal, Small, Medium — 요소 길이 표시 | `16266:140729` |


---

## 5. Design Tokens (Styles & Variables)

> ⚠️ 이 파일의 스타일·변수는 **로컬 정의**라 MCP의 `search_design_system`으로 목록 조회가 안 됩니다.
> 아래는 `get_design_context`로 주요 컴포넌트(Button, Alert, Toast, Tooltip, Card, Avatar, Switch, Content Badge, Skeleton, Checkbox, Textfield, Textarea, Select, Segmented Control, Tab, Category, Pagination 등)를 훑어 **실제로 참조된 스타일**을 수집한 것입니다. 전수는 아닐 수 있습니다 (아래 6장 참고).

### 5.1 Color Styles

#### Semantic (제품 공통)

| 스타일 | 값 |
| --- | --- |
| Semantic/Primary/Normal | `#0066FF` |
| Semantic/Label/Normal | `#171719` |
| Semantic/Label/Strong | `#000000` |
| Semantic/Label/Neutral | `#2E2F33` |
| Semantic/Label/Alternative | `#37383C` (α 0.61) |
| Semantic/Label/Assistive | `#37383C` (α 0.28) |
| Semantic/Label/Disable | `#37383C` |
| Semantic/Background/Normal/Normal | `#FFFFFF` |
| Semantic/Background/Elevated/Normal | `#FFFFFF` |
| Semantic/Background/Transparent/Normal | `#FFFFFF` (α 0) |
| Semantic/Fill/Normal | `#70737C` (α 0.08) |
| Semantic/Fill/Strong | `#70737C` (α 0.16) |
| Semantic/Fill/Alternative | `#70737C` (α 0.05) |
| Semantic/Line/Normal/Normal | `#70737C` |
| Semantic/Line/Normal/Neutral | `#70737C` (α 0.16) |
| Semantic/Line/Normal/Alternative | `#70737C` (α 0.08) |
| Semantic/Interaction/Disable | `#F4F4F5` |
| Semantic/Inverse/Background | `#1B1C1E` |
| Semantic/Inverse/Label | `#F7F7F8` |
| Semantic/Material/Dimmer | `#171719` (α 0.52) |
| Semantic/Static/White | `#FFFFFF` |
| Semantic/Static/Black | `#000000` |
| Semantic/Accent/Foreground/Cyan | `#0098B2` |
| Semantic/Accent/Background/Violet | `#6541F2` |

> Accent는 Foreground/Background 계열로 다색 팔레트(Cyan, Violet 외 다수)가 존재하는 구조. 위 두 개는 샘플링에서 실제 참조가 확인된 값.

#### Primitive / OS

| 스타일 | 값 |
| --- | --- |
| _Initial/Black | `#000000` |
| _Initial/White | `#FFFFFF` |
| _Status/Normal | `#EAF2FE` |
| iOS/Labels/1 Primary | `#000000` |
| iOS/Fills/2 Secondary | `#787880` (α 0.16) |
| iOS/Accent/1 Primary | `#0088FF` |
| iOS/Grays/7 White | `#FFFFFF` |
| iOS/Separators/2 Non-opaque | `#3C3C43` (α 0.36) |

### 5.2 Text Styles — Pretendard JP

| 스타일 | Size | Weight | Line height | Letter spacing |
| --- | --- | --- | --- | --- |
| Heading 2/Bold | 20 | 600 SemiBold | 1.40 | -1.20 |
| Headline 1/Bold | 18 | 600 SemiBold | 1.445 | -0.02 |
| Headline 2/Bold | 17 | 600 SemiBold | 1.412 | 0 |
| Headline 2/Medium | 17 | 500 Medium | 1.412 | 0 |
| Body 1/Normal - Bold | 16 | 600 SemiBold | 1.50 | 0.57 |
| Body 1/Normal - Medium | 16 | 500 Medium | 1.50 | 0.57 |
| Body 2/Normal - Bold | 15 | 600 SemiBold | 1.467 | 0.96 |
| Body 2/Normal - Medium | 15 | 500 Medium | 1.467 | 0.96 |
| Body 2/Normal - Regular | 15 | 400 Regular | 1.467 | 0.96 |
| Label 1/Normal - Bold | 14 | 600 SemiBold | 1.429 | 1.45 |
| Label 1/Normal - Medium | 14 | 500 Medium | 1.429 | 1.45 |
| Label 1/Normal - Regular | 14 | 400 Regular | 1.429 | 1.45 |
| Label 2/Bold | 13 | 600 SemiBold | 1.385 | 1.94 |
| Label 2/Medium | 13 | 500 Medium | 1.385 | 1.94 |
| Caption 1/Bold | 12 | 600 SemiBold | 1.334 | 2.52 |
| Caption 1/Medium | 12 | 500 Medium | 1.334 | 2.52 |
| Caption 2/Medium | 11 | 500 Medium | 1.273 | 3.11 |

계층: `Heading` → `Headline` → `Body` → `Label` → `Caption`. 각 단계에 Bold / Medium / Regular 웨이트.
Reading/Normal 등 일부 변형은 샘플링 범위에서 참조되지 않아 미확인.

#### iOS 네이티브 텍스트 스타일 (SF SD Display)

| 스타일 | Size / Weight / LH / LS |
| --- | --- |
| _iOS/Headline/Emphasized | 17 / 600 / 22 / -0.43 |
| _iOS/Body/Emphasized | 17 / 600 / 22 / -0.43 |
| _iOS/Body/Regular | 17 / 400 / 22 / -0.43 |

### 5.3 Effect Styles

| 스타일 | 값 |
| --- | --- |
| Shadow/Normal/Xsmall | Drop shadow · `#1717171A` · offset (0, 1) |
| iOS/Materials/Chrome | Background blur · radius 64 |

### 5.4 Opacity Variables

투명도는 별도 변수 컬렉션으로 관리됩니다. 확인된 값:

`opacity/5` (0.05) · `opacity/8` (0.08) · `opacity/28` (0.28) · `opacity/35` (0.35) · `opacity/43` (0.43) · `opacity/52` (0.52) · `opacity/61` (0.61) · `opacity/88` (0.88)

### 5.5 CSS 변수 네이밍

코드 출력 시 `--{그룹}/{역할}` 형태로 나옵니다.

`--primary/normal` · `--label/normal|neutral|alternative|assistive|disable|strong` · `--fill/normal|strong|alternative` · `--line/normal/normal|neutral|alternative` · `--background/normal/normal` · `--background/elevated/normal` · `--background/transparent/normal` · `--inverse/background|label` · `--static/white|black` · `--material/dimmer` · `--interaction/disable` · `--accent/foreground/cyan` · `--accent/background/violet` · `--initial/black|white` · `--opacity/N`

---

## 6. 수집 범위 및 한계

**완전히 수집된 것 (파일 전수 덤프)**
- 5개 페이지 전체 노드 트리 (`get_metadata`)
- 모든 컴포넌트 세트 / 컴포넌트 이름과 variant 조합 — 365 세트 / 1,309 컴포넌트

**부분 수집 (샘플링)**
- 색상·타이포·이펙트 스타일: 이 파일의 스타일·변수가 **로컬(미퍼블리시)** 이라 `search_design_system`으로 열거되지 않습니다. 주요 컴포넌트 20여 개의 `get_design_context` 응답에서 참조된 스타일만 모았습니다. Accent 팔레트 전체, Reading 계열 타이포, Shadow 사이즈 전 단계 등은 누락됐을 수 있습니다.

**전체 토큰을 뽑으려면**
1. Figma 데스크톱 앱에서 이 파일을 열고
2. Theme 페이지의 아무 노드나 선택한 뒤
3. `get_variable_defs`(fileKey `uOPoUKFrhZEAgKLcqEZaKV`, 선택한 nodeId)를 호출

또는 Figma REST API `GET /v1/files/:key/variables/local` (Enterprise 플랜 필요).

**참고**: 각 컴포넌트의 상세 사용 가이드는 `https://montage.wanted.co.kr/docs/components/{카테고리}/{컴포넌트}/design` 에 정리되어 있습니다.
