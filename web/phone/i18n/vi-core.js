// Vietnamese: the words every screen shares, the phone layer's own texts, durations, and the data
// for what the game makes up as it goes (relative times, the pet's chatter, the letter writer).
// The other vi-*.js files hold the game's sentences, by source file.
(() => {
    const entries = {
        // the phone layer (web/phone)
        'Open on phone': 'Mở trên điện thoại',
        'Dismiss': 'Bỏ qua',
        'Close': 'Đóng',
        'Previous': 'Trước',
        'Next': 'Tiếp',
        'Type on the front screen': 'Nhập ở màn hình trước',
        'just now': 'vừa xong',
        '{n} min ago': '{n} phút trước',
        '{n} h ago': '{n} giờ trước',
        '{n} d ago': '{n} ngày trước',

        // shared buttons and words
        'Back': 'Quay lại',
        'Yes': 'Có',
        'No': 'Không',
        'OK': 'OK',
        'Okay': 'OK',
        'Cancel': 'Hủy',
        'Accept': 'Đồng ý',
        'Confirm': 'Xác nhận',
        'Continue': 'Tiếp tục',
        'Done': 'Xong',
        'Save': 'Lưu',
        'Load': 'Tải',
        'Buy': 'Mua',
        'Sell': 'Bán',
        'Use': 'Dùng',
        'Select': 'Chọn',
        'Set': 'Đặt',
        'Remove': 'Gỡ',
        'Delete': 'Xóa',
        'Search': 'Tìm',
        'Settings': 'Cài đặt',
        'new!': 'mới!',
        'new': 'mới',
        'Loading...': 'Đang tải...',
        'Congratulations!': 'Chúc mừng!',
        'Are you sure?': 'Bạn có chắc không?',
        'Something went wrong!': 'Đã có lỗi xảy ra!',
        'Less than a second': 'Chưa đến một giây',

        // names with a count, as the lists write them: "LOLLIPOP (x3)"
        '{t:item} (x{n})': '{t:item} (x{n})',
        '{t:item} x{n}': '{t:item} x{n}',
        '{t:item} (x∞)': '{t:item} (x∞)',
        '★ {t:item} (x{n})': '★ {t:item} (x{n})',
        '★ {t:item} (x∞)': '★ {t:item} (x∞)',
        'abandon': 'bỏ rơi',
        'room': 'phòng',

        // sentences the game breaks around a block element: each half is shown on its own
        "You don't have a": 'Bạn không có',
        'purchase some from the shop using': 'hãy mua ở cửa hàng bằng',
        'Are you sure you want to send': 'Bạn có chắc muốn đưa',
        'back to their home planet?': 'về hành tinh quê nhà không?',
        'Try to predict your opponents next stance': 'Hãy đoán tư thế tiếp theo của đối thủ',
        'and mimic them!': 'rồi bắt chước theo!',

        // theme names, as the theme list shows them
        'default': 'mặc định',
        'sunset': 'hoàng hôn',
        'lavender': 'oải hương',
        'pink': 'hồng',
        'azure': 'xanh da trời',
        'gray': 'xám',
        'red': 'đỏ',
        'purple': 'tím',
        'black': 'đen',
        'slateblue': 'xanh xám',
    };

    // humanizeExactDuration: "2d 3h 5m", "45s", ... every run of d, h, m, s in that order.
    const UNITS = [['d', 'ngày'], ['h', 'giờ'], ['m', 'phút'], ['s', 'giây']];
    for (let mask = 1; mask < 16; mask++) {
        const used = UNITS.filter((unit, i) => mask & (1 << i));
        const name = (i) => 'n' + (i ? i + 1 : '');
        const key = used.map(([letter], i) => '{' + name(i) + '}' + letter).join(' ');
        entries[key] = used.map(([, word], i) => '{' + name(i) + '} ' + word).join(' ');
    }

    PhoneWorld.i18n.add(entries);

    const momentLocale = {
        months: 'tháng 1_tháng 2_tháng 3_tháng 4_tháng 5_tháng 6_tháng 7_tháng 8_tháng 9_tháng 10_tháng 11_tháng 12'.split('_'),
        monthsShort: 'Thg 1_Thg 2_Thg 3_Thg 4_Thg 5_Thg 6_Thg 7_Thg 8_Thg 9_Thg 10_Thg 11_Thg 12'.split('_'),
        weekdays: 'chủ nhật_thứ hai_thứ ba_thứ tư_thứ năm_thứ sáu_thứ bảy'.split('_'),
        weekdaysShort: 'CN_T2_T3_T4_T5_T6_T7'.split('_'),
        weekdaysMin: 'CN_T2_T3_T4_T5_T6_T7'.split('_'),
        meridiem: (hours, minutes, isLower) => (hours < 12 ? (isLower ? 'sa' : 'SA') : (isLower ? 'ch' : 'CH')),
        meridiemParse: /sa|ch/i,
        isPM: (input) => /^ch$/i.test(input),
        relativeTime: {
            future: '%s nữa',
            past: '%s trước',
            s: 'vài giây',
            ss: '%d giây',
            m: 'một phút',
            mm: '%d phút',
            h: 'một giờ',
            hh: '%d giờ',
            d: 'một ngày',
            dd: '%d ngày',
            w: 'một tuần',
            ww: '%d tuần',
            M: 'một tháng',
            MM: '%d tháng',
            y: 'một năm',
            yy: '%d năm',
        },
        dayOfMonthOrdinalParse: /\d{1,2}/,
        ordinal: (number) => number,
        week: { dow: 1, doy: 4 },
    };

    // generateRandomSentence: "slot1 slot2 slot3", or "questionStarter slot3".
    const wordBank = {
        slot1: [
            'Tớ', 'Cậu', 'Chúng mình', 'Họ', 'Anh ấy', 'Cô ấy', 'Nó', 'Ai đó', 'Không ai', 'Mọi người',
            'Chó', 'Mèo', 'Chim', 'Chuột', 'Cá', 'Thỏ', 'Cáo', 'Gấu', 'Bò', 'Lợn', 'Thằn lằn', 'Rùa',
            'Quái vật', 'Hồn ma', 'Người ngoài hành tinh', 'Rô bốt', 'Phù thủy', 'Người hùng', 'Kẻ xấu', 'Nàng tiên', 'Rồng',
            'Bạn bè', 'Người lạ', 'Người dẫn đầu', 'Bố mẹ', 'Em bé', 'Cô giáo', 'Cả đội', 'Cả nhóm',
            'Cái bóng', 'Ánh sáng', 'Giấc mơ', 'Phép thuật', 'Ngôi sao', 'Tiếng vọng', 'Thời gian', 'Ý tưởng',
        ],
        slot2: [
            'yêu', 'muốn', 'thấy', 'mở', 'xem', 'cảm nhận', 'cần', 'ăn', 'chơi', 'nghe', 'tìm', 'chạm vào', 'thích',
            'mang', 'làm rơi', 'giấu', 'tặng', 'lấy', 'nói về', 'đóng', 'nghĩ về', 'thử', 'làm', 'xây', 'làm vỡ', 'sửa',
            'chạy theo', 'nhảy qua', 'trèo lên', 'bay quanh', 'bơi cùng', 'đi cùng', 'đuổi theo', 'trốn khỏi',
            'cười với', 'khóc vì', 'hét vào', 'thì thầm với', 'hát cho', 'cãi nhau với',
            'mơ về', 'tưởng tượng', 'khám phá', 'nhớ', 'quên', 'đoán', 'nghi ngờ', 'tự hỏi về', 'tin vào', 'biết',
            'giúp', 'chia sẻ', 'đổi', 'ôm', 'hôn', 'cù', 'dọa', 'đi theo', 'ngắm', 'lắng nghe',
            'vẽ', 'tô màu', 'viết', 'đọc', 'đếm', 'đo', 'nấu', 'dọn', 'trang trí', 'thiết kế',
        ],
        slot3: [
            'đồ chơi', 'trò chơi', 'câu đố', 'búp bê', 'rô bốt', 'hình dán', 'gấu bông', 'quả bóng', 'lá bài', 'xúc xắc',
            'thức ăn', 'đồ ăn vặt', 'kẹo', 'trái cây', 'bánh quy', 'bánh ngọt', 'nước ép', 'sữa', 'cơm', 'cá', 'súp', 'bánh mì', 'kem',
            'âm nhạc', 'bài hát', 'cái chuông', 'cái trống', 'giọng nói', 'tiếng vọng', 'tiếng ồn', 'tiếng sáo', 'giai điệu',
            'niềm vui', 'nỗi buồn', 'cơn buồn ngủ', 'sự tò mò', 'sự cô đơn', 'niềm tự hào',
            'tình yêu', 'thời gian', 'ánh sáng', 'bóng tối', 'giấc mơ', 'ý tưởng', 'phép thuật', 'ngôi sao', 'bí mật', 'điều bất ngờ', 'điều ước',
            'cái mũ', 'quyển sách', 'cây bút', 'cái hộp', 'bản đồ', 'đồng xu', 'cái ghế', 'cái chăn', 'cái gối', 'cái giường', 'cửa sổ', 'cái gương', 'chìa khóa', 'cánh cửa',
            'cái túi', 'cái đèn', 'tách trà', 'găng tay', 'chiếc nhẫn', 'vòng cổ', 'đồng hồ', 'điện thoại', 'màn hình', 'cái nút',
            'đám mây', 'cơn mưa', 'tuyết', 'mặt trời', 'mặt trăng', 'cái cây', 'bông hoa', 'chiếc lá', 'hòn đá', 'cát', 'lửa', 'nước', 'gió', 'sương mù',
            'lâu đài', 'tòa tháp', 'cây cầu', 'con đường', 'căn phòng', 'ngôi nhà', 'trường học', 'khu rừng', 'hang động', 'hòn đảo', 'hành tinh',
            'màu sắc', 'hình dạng', 'con số', 'chữ cái', 'câu chuyện', 'trò đùa', 'sự thật', 'thử thách',
            'ngọn núi', 'thung lũng', 'dòng sông', 'cái hồ', 'đại dương', 'sa mạc', 'núi lửa', 'sao chổi', 'dải ngân hà',
            'áo giáp', 'thanh kiếm', 'cái khiên', 'cây cung', 'mũi tên', 'vương miện', 'áo choàng', 'cây đũa phép',
            'bức tranh', 'bức tượng', 'bài thơ', 'mẩu giấy', 'tin nhắn', 'tín hiệu', 'lá cờ', 'biển báo',
            'năng lượng', 'tia lửa', 'ngọn lửa', 'ảo ảnh', 'cánh cổng', 'linh hồn',
        ],
        questionStarters: [
            'Đâu là', 'Ai có', 'Cho tớ xin', 'Cậu có thích', 'Đây có phải là',
            'Sao lại có', 'Làm sao để có', 'Bao giờ thì có', 'Cậu có thấy', 'Cậu có nghe thấy',
            'Ở đây có', 'Tớ có nên lấy', 'Mình thử', 'Cậu muốn', 'Tớ xem được',
            'Sẽ ra sao nếu có', 'Tớ chạm vào được', 'Cậu nghĩ sao về', 'Có thật là có', 'Mình cùng chơi với',
            'Có bao nhiêu', 'Giả sử có', 'Cậu còn nhớ', 'Hay là mình tìm', 'Cậu có tin vào',
            'Cậu giúp tớ tìm', 'Mình có nên đợi', 'Khi nào mình có', 'Có an toàn không khi chạm vào',
        ],
    };

    // The letter writer chains words that follow each other somewhere in this text. First person,
    // everyday, one thought per sentence: the same kind of text as the game's English one.
    const story = `
        Tôi là một thú cưng nhỏ sống trong một căn phòng ấm áp. Tôi thích ngắm mặt trời qua cửa sổ mỗi buổi sáng.
        Tôi luôn mơ về một ngày được đi thật xa. Tôi muốn thấy biển và những ngọn núi cao. Tôi biết bạn cũng muốn đi cùng tôi.
        Hôm nay tôi rất vui vì bạn đã đến thăm tôi. Hôm nay trời mưa nên tôi ở nhà đọc sách. Hôm nay tôi học được một điều mới ở trường.
        Bạn là người bạn tốt nhất của tôi. Bạn có nhớ lần đầu chúng ta gặp nhau không. Bạn luôn làm tôi cười mỗi khi tôi buồn.
        Bạn có khỏe không. Bạn đã ăn cơm chưa. Bạn nhớ mặc ấm khi trời lạnh nhé. Bạn hãy đến chơi với tôi vào cuối tuần.
        Chúng ta hãy cùng nhau đi công viên vào ngày mai. Chúng ta sẽ chơi trò chơi và ăn kem. Chúng ta là những người bạn thân mãi mãi.
        Chúng ta có thể cùng nấu một bữa ăn thật ngon. Chúng ta nên viết thư cho nhau nhiều hơn.
        Tôi nhớ bạn rất nhiều. Tôi nhớ những ngày chúng ta chơi ở công viên. Tôi nhớ món bánh mà bạn làm cho tôi.
        Tôi mong bạn luôn khỏe mạnh và hạnh phúc. Tôi mong sớm được gặp lại bạn. Tôi mong lá thư này làm bạn vui.
        Tôi vừa trồng một cái cây nhỏ trong vườn. Cái cây lớn lên mỗi ngày nhờ nắng và nước. Tôi sẽ tặng bạn quả ngọt đầu tiên.
        Tôi có một bí mật muốn kể cho bạn nghe. Tôi đã tìm thấy một ngôi sao rơi sau nhà. Ngôi sao ấy sáng như một giấc mơ đẹp.
        Mẹ tôi nói rằng tình bạn là món quà quý nhất. Bố tôi dạy tôi câu cá ở dòng sông gần nhà. Em tôi thích hát và nhảy suốt cả ngày.
        Gia đình tôi gửi lời chào đến bạn. Gia đình tôi mời bạn đến ăn tối vào thứ bảy. Cả nhà tôi đều yêu quý bạn.
        Cảm ơn bạn vì món quà thật đẹp. Cảm ơn bạn đã luôn ở bên tôi. Cảm ơn bạn vì lá thư ấm áp hôm trước.
        Xin lỗi vì tôi trả lời thư muộn. Xin lỗi vì hôm đó tôi đã không đến được. Xin lỗi bạn nếu tôi làm bạn buồn.
        Chúc bạn một ngày thật vui. Chúc bạn ngủ ngon và mơ những giấc mơ đẹp. Chúc bạn sinh nhật vui vẻ và nhiều quà.
        Chúc mừng bạn đã lớn thêm một tuổi. Chúc mừng bạn có ngôi nhà mới thật đẹp.
        Hãy kể cho tôi nghe về ngày hôm nay của bạn. Hãy giữ gìn sức khỏe và ăn thật nhiều rau. Hãy viết thư cho tôi khi bạn rảnh nhé.
        Hãy đến chơi với tôi khi trời đẹp. Hãy tin rằng mọi chuyện rồi sẽ tốt đẹp.
        Mùa xuân đến rồi và hoa nở khắp nơi. Mùa hè này tôi sẽ đi biển cùng gia đình. Mùa thu lá vàng rơi đầy con đường nhỏ. Mùa đông tôi thích uống sữa nóng bên cửa sổ.
        Trời hôm nay thật đẹp và gió thật mát. Trời tối rồi nên tôi phải đi ngủ. Trời mưa làm khu vườn xanh hơn.
        Ở trường tôi có nhiều bạn mới. Ở trường cô giáo dạy chúng tôi vẽ và hát. Ở nhà tôi có một con mèo rất lười. Ở công viên có một cái hồ đầy cá vàng.
        Món ăn tôi thích nhất là bánh mì và trứng. Món quà tôi muốn nhất là một quả bóng mới. Món súp mẹ nấu luôn ngon nhất.
        Khi tôi buồn tôi thường nghe nhạc. Khi tôi vui tôi muốn chia sẻ với bạn. Khi nào bạn rảnh thì đến chơi nhé. Khi lớn lên tôi muốn làm bác sĩ.
        Một ngày nào đó tôi sẽ bay lên mặt trăng. Một ngày nào đó chúng ta sẽ cùng đi khắp thế giới. Một người bạn tốt quý hơn vàng.
        Nếu bạn cần giúp đỡ thì hãy gọi tôi. Nếu trời không mưa thì chúng ta đi câu cá. Nếu bạn buồn thì hãy nhớ rằng tôi luôn ở đây.
        Vì bạn mà mỗi ngày của tôi đều vui hơn. Vì trời lạnh nên tôi mặc áo ấm. Vì yêu thích âm nhạc nên tôi học chơi trống.
        Cuộc sống thật đẹp khi có bạn bè. Cuộc sống là một chuyến đi dài và thú vị.
        Đêm qua tôi mơ thấy chúng ta bay giữa những đám mây. Đêm nay trăng tròn và sáng lắm. Đêm khuya rồi nên tôi phải ngủ thôi.
        Sáng nay tôi dậy sớm để tưới cây. Sáng mai tôi sẽ đi chợ mua trái cây. Tối nay tôi sẽ nấu món cá mà bạn thích.
        Tuần sau là sinh nhật của tôi và tôi mời bạn đến dự. Tuần trước tôi đã thắng một trò chơi ở khu trò chơi.
        Rất vui vì được làm bạn với bạn. Rất mong nhận được thư của bạn. Rất nhớ những ngày vui vẻ bên nhau.
        Gửi bạn những lời chúc tốt đẹp nhất. Gửi bạn thật nhiều niềm vui và tiếng cười. Yêu bạn thật nhiều và nhớ bạn thật nhiều.
        Hẹn gặp lại bạn vào một ngày đẹp trời. Hẹn bạn ở công viên vào sáng chủ nhật. Tạm biệt và giữ gìn sức khỏe nhé.
    `;

    PhoneWorld.i18n.data = {
        momentLocale,
        wordBank,
        story,
        storyStartingWords: [
            'tôi', 'bạn', 'chúng', 'hôm', 'hãy', 'chúc', 'cảm', 'xin', 'khi', 'nếu', 'vì', 'một', 'mùa', 'trời', 'ở',
            'món', 'gia', 'mẹ', 'bố', 'đêm', 'sáng', 'tối', 'tuần', 'rất', 'gửi', 'hẹn', 'cuộc',
        ],
        // Words a letter should not end on (the starting words are added to these by the game's rule).
        storyForbiddenEndWords: ['và', 'nhưng', 'để', 'rằng', 'của', 'ở', 'không', 'hay', 'thì', 'là', 'với', 'cho', 'những', 'các'],
    };
})();
