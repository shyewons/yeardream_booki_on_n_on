// 정보 화면 (시작 화면 오른쪽 아래 '정보' 버튼, 2026-11-30 낙준).
// 만든 사람 · 사용한 기술 · 모델과 데이터의 라이선스를 한곳에 모은다. 내용은 저장소 README 의 '팀' · '사용한 모델 · 데이터 · 에셋과 라이선스' 표와 같게 유지한다.
// Kanana 2(Kanana Open License)를 쓰면 화면에 'Powered by Kanana' 를 표시해야 한다. 시작 화면 왼쪽 아래에도 적어 두었다.
import './AboutPage.css'

const TEAM = [
    { id: 'shyewons', role: '팀장 · 화면 디자인과 에셋 · 프로젝트 기본 구조 · 문서' },
    { id: 'hihiimj', role: '맞춤법 교정 파이프라인(교정 · 근거 검색 · 설명) · 모델 평가 · 문서' },
    { id: 'taekgeun0816-creator', role: '별명 · 목장 · 새 책 화면, 나의 기록 · 의상 보상 · 옷장' },
    { id: 'SnNiFe', role: '입력 검사 · 책과 글 백엔드 · DB 설계 · 글쓰기 화면 · 책 출력 · 통합' },
]

const STACK = [
    ['화면', 'React · Vite'],
    ['서버', 'Python · FastAPI · MySQL'],
    ['맞춤법 교정', 'et5-typos-corrector'],
    ['근거 검색', 'KURE-v1 · ChromaDB · Kiwi (한글 맞춤법 규정에서 찾기)'],
    ['설명 · 표현 추천', 'Kanana (카카오)'],
]

const LICENSES = [
    ['j5ng/et5-typos-corrector', 'j5ng', 'Apache-2.0'],
    ['kakaocorp/kanana-1.5-2.1b-instruct-2505', '카카오', 'Apache 2.0'],
    ['kakaocorp/kanana-2-3b-instruct', '카카오', 'Kanana Open License'],
    ['nlpai-lab/KURE-v1', '고려대학교 NLP&AI 연구실', 'MIT'],
    ['BAAI/bge-m3', 'BAAI', 'MIT'],
    ["「'한글 맞춤법', '표준어 규정' 해설」(2018)", '국립국어원', '비영리 교육 목적으로 출처를 밝혀 사용'],
    ['Kiwi (kiwipiepy)', 'bab2min', '배포처 라이선스를 따름'],
    ['글꼴 Paperlogy(페이퍼로지)', '이주임 · 김도균 / 피티앤', 'SIL Open Font License 1.1'],
    ['그림 (배경 · 캐릭터 · 아이콘)', '팀 (AI 이미지 생성 도구를 활용해 제작 · 편집)', '팀 제작물'],
]

export default function AboutPage({ onBack }) {
    return <main className="about" aria-labelledby="about-title">
        <header className="about__header">
            <button type="button" className="ui-button ui-button--secondary ui-button--small" onClick={onBack}>
                <span aria-hidden="true">←</span> 처음으로
            </button>
        </header>

        <section className="about__panel">
            <h1 className="ui-title" id="about-title">북실북실 정보</h1>
            <div className="about__scroll" tabIndex={0}>
                <p className="about__lead">아이가 한 문장씩 일기와 동화를 쓰면, 맞춤법을 고쳐 주고 왜 고쳤는지 쉬운 말로 알려 주는 글쓰기 서비스예요.
                    이어드림스쿨 파이널 프로젝트로 북엔드와 함께 만들었어요.</p>

                <h2>만든 사람 · 팀 북이온앤온</h2>
                <ul className="about__team">
                    {TEAM.map((m) => <li key={m.id}><strong>@{m.id}</strong><span>{m.role}</span></li>)}
                </ul>

                <h2>사용한 기술</h2>
                <dl className="about__stack">
                    {STACK.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
                </dl>

                <h2>모델 · 데이터 · 에셋과 라이선스</h2>
                <div className="about__table">
                    <table>
                        <thead><tr><th scope="col">이름</th><th scope="col">만든 곳</th><th scope="col">라이선스</th></tr></thead>
                        <tbody>{LICENSES.map(([n, by, lic]) => <tr key={n}><td>{n}</td><td>{by}</td><td>{lic}</td></tr>)}</tbody>
                    </table>
                </div>
                <p className="about__note">그 밖의 라이브러리(FastAPI, React, transformers, ChromaDB 등)는 각 패키지의 라이선스를 따라요.
                    모든 모델은 서비스 서버 안에서 실행되어, 아이가 쓴 글을 외부 AI 서비스로 보내지 않아요.</p>
                <p className="about__kanana">Powered by Kanana</p>
            </div>
        </section>
    </main>
}
