# Vietnamese glossary for the game dictionaries

Every `vi-*.js` dictionary uses these words for these things, so a menu and the sentence that
mentions it agree. Tone: friendly, casual mobile-game Vietnamese; the player is "bạn"; the pet is
"thú cưng" or called by its name. Always fully accented, NFC.

Kept as they are: `Tamaweb`, `Rear Tamagotchi`, `Hubchi`, `HyperOS`, `OK`, `$`, numbers, emoji.

## Buttons and common words

| English | Vietnamese |
|---|---|
| Back | Quay lại |
| Yes / No | Có / Không |
| OK | OK |
| Cancel | Hủy |
| Accept | Đồng ý |
| Confirm | Xác nhận |
| Close | Đóng |
| Next / Previous | Tiếp / Trước |
| Continue | Tiếp tục |
| Done | Xong |
| Save / Load | Lưu / Tải |
| Buy / Sell | Mua / Bán |
| Price | Giá |
| Use | Dùng |
| Select / Choose | Chọn |
| Set | Đặt |
| Remove | Gỡ |
| Delete | Xóa |
| Search | Tìm |
| Settings | Cài đặt |
| new! | mới! |
| Loading... | Đang tải... |
| Congratulations! | Chúc mừng! |
| Are you sure? | Bạn có chắc không? |
| Something went wrong! | Đã có lỗi xảy ra! |
| locked / unlocked | bị khóa / đã mở khóa |
| owned | đã có |
| free | miễn phí |

## The pet and its needs

| English | Vietnamese |
|---|---|
| pet | thú cưng |
| egg | trứng |
| hunger (stat) | độ no |
| hungry | đói |
| sleep (stat) | giấc ngủ |
| sleepy / tired | buồn ngủ / mệt |
| fun (stat) | niềm vui |
| bored | chán |
| health (stat) | sức khỏe |
| sick | ốm |
| discipline | kỷ luật |
| cleanliness / dirty | độ sạch / bẩn |
| bladder | nhu cầu vệ sinh |
| care rating | điểm chăm sóc |
| happy / sad / angry | vui / buồn / giận |
| expression (skill) | biểu cảm |
| logic (skill) | tư duy |
| endurance (skill) | sức bền |
| skill | kỹ năng |
| trait | tính cách |
| buff | hiệu ứng |
| baby / child / teen / adult / elder | em bé / trẻ con / thiếu niên / trưởng thành / cao tuổi |
| life stage | giai đoạn |
| evolve / evolution | tiến hóa / sự tiến hóa |
| generation | thế hệ |
| birthday | sinh nhật |
| age | tuổi |
| friend / friends list | bạn / danh sách bạn bè |
| family / family tree | gia đình / cây gia phả |
| parent / offspring | bố mẹ / con |
| wedding / marry | đám cưới / kết hôn |
| ghost / angel / devil | hồn ma / thiên thần / ác quỷ |
| death / die | qua đời |
| animal (the pet's own little animals) | con vật |
| plant / garden | cây / khu vườn |
| water (a plant) / harvest | tưới / thu hoạch |

## Things and money

| English | Vietnamese |
|---|---|
| gold | vàng |
| mission pts / mission points | điểm nhiệm vụ |
| food | thức ăn |
| snack | đồ ăn vặt |
| treat | bánh thưởng |
| meal | bữa ăn |
| ingredient / recipe | nguyên liệu / công thức |
| cook | nấu ăn |
| medicine | thuốc |
| item | vật phẩm |
| toy | đồ chơi |
| accessory | phụ kiện |
| furniture | nội thất |
| room / background | phòng / phông nền |
| shell (the device skin) | vỏ máy |
| theme | giao diện |
| gift | quà |
| mail / letter | thư / lá thư |
| code | mã |
| username | tên người dùng |
| character | nhân vật |
| inventory / stash | túi đồ / kho đồ |
| mission / achievement / reward | nhiệm vụ / thành tựu / phần thưởng |
| job / work | công việc / làm việc |
| pay / salary | tiền công |

## Places and activities

| English | Vietnamese |
|---|---|
| home | nhà |
| park | công viên |
| mall | trung tâm mua sắm |
| market | chợ |
| shop / store | cửa hàng |
| clinic / hospital | phòng khám / bệnh viện |
| doctor | bác sĩ |
| school / class | trường học / lớp học |
| post office | bưu điện |
| arcade | khu trò chơi |
| game / minigame | trò chơi / trò chơi nhỏ |
| fortune teller | thầy bói |
| daycare | nhà trẻ |
| vacation | kỳ nghỉ |
| restaurant | nhà hàng |
| fishing / fish | câu cá / cá |
| bath / bathroom | tắm / phòng tắm |
| kitchen | nhà bếp |
| bedroom | phòng ngủ |
| underworld | địa phủ |
| homeworld | quê nhà |
| go out / outside | ra ngoài / bên ngoài |
| visit | ghé thăm |
| play date | hẹn đi chơi |
| score / high score | điểm / điểm cao |
| win / lose | thắng / thua |

## Time

`{n}d {n2}h {n3}m` durations and "3 days ago"-style times are handled in `vi-core.js`; do not add
entries for them.

## Writing entries

Each `vi-*.js` file is `PhoneWorld.i18n.add({ 'English as shown': 'Tiếng Việt', ... });`. The key
is the text as the page's translator meets it (`web/phone/i18n.js`):

- A sentence ends at a `<br>` and at any block element (`div`, `p`, `button`, `h1`, `li`, ...).
  Each side is its own entry.
- Inline elements inside a sentence (`b`, `i`, `u`, `em`, `strong`, `small`, `span`, `a`, `img`,
  `sup`, `sub`, `label`, `c-sprite`) are numbered slots in order: `{0}`, `{1}`, ... The text
  inside such an element is an entry of its own. `App.getIcon(...)` is an `<i>`, `App.getBadge(...)`
  a `<span>`, `getCSprite()` and the other `...CSprite(...)` helpers a `<c-sprite>`: all slots.
- An icon or name element at the very start or end of a sentence may be left out of the key: the
  translator tries the sentence with and without them. Keep them when the Vietnamese needs to
  move them.
- Text the code puts in with `${...}`: `{name}`-style for what the player typed or a pet's name
  (kept as it is; any word works: `{pet}`, `{friend}`, `{q}`); `{t:item}`-style for a game word
  that has its own entry (a food, an item, a place: it is looked up); `{n}`, `{n2}`, `{n3}` for
  numbers.
- Whitespace and letter case do not matter for matching. An ALL-CAPITALS source gets an
  all-capitals translation automatically.
- Names shown from definition keys (foods, items, rooms) are entries in lower case as written in
  the source: `'red bowol': '...'`.

`node web/tools/i18n-coverage.js --file <source file> [--lines from-to]` prints what is still
uncovered, already laid out as the translator sees it, with `${}` where the code puts something
in. `LOOSE` means the words are in some key but the translator would not match it as written.
