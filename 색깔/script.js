document.addEventListener('DOMContentLoaded', () => {
    const gallery = document.getElementById('color-gallery');

    // color.json 데이터를 스크립트에 직접 포함
    const colors = {
        "#222D30" : "357 픽셀 - 1,428",
        "#24344E" : "352 픽셀 - 1408",
        "#46505E" : "166 픽셀 - 664",
        "#597195" : "57 픽셀 - 228",
        
        "#283E7F" : "564 픽셀 - 2256",
        
        "#365FD2" : "510 픽셀 - 2040",
        "#5085E0" : "138 픽셀 - 552",

        "#81B8EB" : "222 픽셀 - 888",

        "#BEE3F4" : "126 픽셀 - 504",
        "#E8FAFA" : "122 픽셀 - 488",

        "#635F41" : "228 픽셀 - 912",
        "#AB973C" : "71 픽셀 - 284",
        "#DED042" : "52 픽셀 - 208",
        "#9FAC8A" : "40 픽셀 - 160",
        "#DFE57A" : "34 픽셀 - 136",
        "#EDF5C4" : "33 픽셀 - 132",

        "#2440BA" : "298 픽셀 - 1192 - #365FD2로 통폐합",

        "#75714B" : "124 픽셀 - 496",
        "#504D37" : "104 픽셀 - 416",

        "#273B6E" : "311 픽셀 - 1244",
        "#28418F" : "253 픽셀 - 1012",
        
        "#6EA8E7" : "114 픽셀 - 456",
        "#93C7EE" : "108 픽셀 - 432",
    };

    // 색상 데이터를 기반으로 갤러리 생성
    try {
        for (const [hex, description] of Object.entries(colors)) {
            const card = document.createElement('div');
            card.className = 'color-card';

            const swatch = document.createElement('div');
            swatch.className = 'color-swatch';
            swatch.style.backgroundColor = hex;

            const desc = document.createElement('p');
            desc.className = 'color-description';
            desc.textContent = `${description} (${hex})`;

            card.appendChild(swatch);
            card.appendChild(desc);
            gallery.appendChild(card);
        }
    } catch (error) {
        console.error('갤러리를 생성하는 중 오류가 발생했습니다:', error);
        gallery.innerHTML = '<p>색상을 불러오는 데 문제가 발생했습니다.</p>';
    }
});
