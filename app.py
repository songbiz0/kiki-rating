import streamlit as st
import trueskill
import pandas as pd
from datetime import datetime
import json

# 페이지 설정
st.set_page_config(
    page_title="보드게임 TrueSkill 점수",
    page_icon="🎲",
    layout="wide"
)

# TrueSkill 환경 설정
trueskill.setup()

# 세션 상태 초기화
if 'players' not in st.session_state:
    st.session_state.players = {}

def get_skill_score(rating):
    """실제 표시할 점수를 계산합니다"""
    raw_score = rating.mu - 3 * rating.sigma
    return int(raw_score * 100)

def add_player(name):
    """새 플레이어 추가"""
    if name and name not in st.session_state.players:
        st.session_state.players[name] = trueskill.Rating()
        return True
    return False

def update_ratings(winners):
    """게임 결과를 바탕으로 레이팅 업데이트"""
    if len(winners) < 2:
        return False
    
    # 각 플레이어를 1인 팀으로 구성
    teams = [[st.session_state.players[name]] for name in winners]
    ranks = list(range(len(winners)))
    
    # 레이팅 업데이트
    updated_teams = trueskill.rate(teams, ranks=ranks)
    
    # 업데이트된 레이팅 저장
    for i, name in enumerate(winners):
        st.session_state.players[name] = updated_teams[i][0]
    
    return True

def get_leaderboard():
    """리더보드 데이터 생성"""
    if not st.session_state.players:
        return pd.DataFrame()
    
    data = []
    for name, rating in st.session_state.players.items():
        score = get_skill_score(rating)
        data.append({
            '이름': name,
            '점수': f'{score:,}',
            '순점수': score,  # 정렬용
            'μ': f'{rating.mu:.1f}',
            'σ': f'{rating.sigma:.1f}'
        })
    
    df = pd.DataFrame(data)
    df = df.sort_values('순점수', ascending=False).reset_index(drop=True)
    df.index = df.index + 1  # 순위를 1부터 시작
    df = df.drop('순점수', axis=1)  # 정렬용 컬럼 제거
    return df

# 메인 타이틀
st.title("🎲 보드게임 TrueSkill 점수 관리")
st.markdown("---")

# 사이드바 - 플레이어 관리
with st.sidebar:
    st.header("👥 플레이어 관리")
    
    # 새 플레이어 추가
    new_player = st.text_input("새 플레이어 이름", key="new_player_input")
    if st.button("추가", type="primary"):
        if add_player(new_player):
            st.success(f"✅ {new_player}님이 추가되었습니다!")
            st.rerun()
        else:
            st.error("⚠️ 이미 존재하는 이름이거나 빈 이름입니다.")
    
    st.markdown("---")
    
    # 현재 등록된 플레이어 목록
    st.subheader("📋 등록된 플레이어")
    if st.session_state.players:
        for name in sorted(st.session_state.players.keys()):
            score = get_skill_score(st.session_state.players[name])
            st.text(f"• {name} ({score:,}점)")
    else:
        st.info("아직 등록된 플레이어가 없습니다.")
    
    st.markdown("---")
    
    # 데이터 관리
    st.subheader("💾 데이터 관리")
    
    # 데이터 내보내기
    if st.session_state.players:
        export_data = {}
        for name, rating in st.session_state.players.items():
            export_data[name] = {'mu': rating.mu, 'sigma': rating.sigma}
        
        json_string = json.dumps(export_data, ensure_ascii=False, indent=2)
        st.download_button(
            label="📥 데이터 백업 다운로드",
            data=json_string,
            file_name=f"trueskill_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )
    
    # 데이터 가져오기
    uploaded_file = st.file_uploader("📤 백업 파일 업로드", type=['json'])
    if uploaded_file is not None:
        try:
            data = json.load(uploaded_file)
            new_players = {}
            for name, rating_data in data.items():
                new_players[name] = trueskill.Rating(
                    mu=rating_data['mu'], 
                    sigma=rating_data['sigma']
                )
            st.session_state.players = new_players
            st.success("✅ 데이터를 성공적으로 불러왔습니다!")
            st.rerun()
        except Exception as e:
            st.error(f"⚠️ 파일을 읽을 수 없습니다: {e}")

# 메인 컨텐츠 - 탭으로 구성
tab1, tab2, tab3 = st.tabs(["🎮 게임 결과 입력", "🏆 순위표", "📊 통계"])

with tab1:
    st.header("게임 결과 입력")
    st.info("💡 순위대로 플레이어를 선택하세요 (1등부터)")
    
    # 현재 등록된 플레이어가 있는지 확인
    if not st.session_state.players:
        st.warning("먼저 왼쪽 사이드바에서 플레이어를 추가해주세요!")
    else:
        # 게임 참가자 선택
        game_players = []
        player_list = ["선택하세요"] + sorted(st.session_state.players.keys())
        
        col1, col2 = st.columns(2)
        
        with col1:
            for i in range(1, 6):  # 최대 5등까지
                player = st.selectbox(
                    f"{i}등",
                    player_list,
                    key=f"rank_{i}"
                )
                if player != "선택하세요":
                    game_players.append(player)
        
        with col2:
            for i in range(6, 11):  # 6등~10등 (필요시)
                player = st.selectbox(
                    f"{i}등",
                    player_list,
                    key=f"rank_{i}"
                )
                if player != "선택하세요":
                    game_players.append(player)
        
        # 중복 체크
        if len(game_players) != len(set(game_players)):
            st.error("⚠️ 같은 플레이어를 여러 순위에 선택할 수 없습니다!")
        elif len(game_players) >= 2:
            st.success(f"✅ {len(game_players)}명이 참가합니다")
            
            if st.button("🎯 점수 업데이트", type="primary", use_container_width=True):
                if update_ratings(game_players):
                    st.balloons()  # 축하 애니메이션
                    st.success("점수가 업데이트되었습니다!")
                    
                    # 결과 표시
                    st.subheader("📈 업데이트된 점수")
                    result_data = []
                    for rank, name in enumerate(game_players, 1):
                        score = get_skill_score(st.session_state.players[name])
                        result_data.append({
                            '순위': f'{rank}등',
                            '이름': name,
                            '점수': f'{score:,}'
                        })
                    
                    result_df = pd.DataFrame(result_data)
                    st.table(result_df)
                    
                    # 페이지 새로고침을 위한 버튼
                    if st.button("새 게임 입력"):
                        st.rerun()
        elif len(game_players) == 1:
            st.warning("최소 2명 이상 선택해주세요")

with tab2:
    st.header("🏆 전체 순위표")
    
    leaderboard = get_leaderboard()
    
    if not leaderboard.empty:
        # 순위표 표시
        st.dataframe(
            leaderboard,
            use_container_width=True,
            height=min(len(leaderboard) * 40 + 40, 600)
        )
        
        # 1등 강조
        if len(leaderboard) > 0:
            winner = leaderboard.iloc[0]['이름']
            winner_score = leaderboard.iloc[0]['점수']
            st.markdown(f"### 🥇 현재 1등: **{winner}** ({winner_score}점)")
    else:
        st.info("아직 게임 기록이 없습니다. 게임 결과를 입력해주세요!")

with tab3:
    st.header("📊 통계")
    
    if st.session_state.players and len(st.session_state.players) >= 2:
        # 점수 분포 차트
        scores_data = []
        for name, rating in st.session_state.players.items():
            scores_data.append({
                'name': name,
                'score': get_skill_score(rating)
            })
        
        scores_df = pd.DataFrame(scores_data)
        scores_df = scores_df.sort_values('score', ascending=True)
        
        # 바 차트
        st.subheader("점수 분포")
        st.bar_chart(scores_df.set_index('name')['score'])
        
        # 통계 정보
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("총 플레이어 수", f"{len(st.session_state.players)}명")
        
        with col2:
            avg_score = sum(get_skill_score(r) for r in st.session_state.players.values()) / len(st.session_state.players)
            st.metric("평균 점수", f"{int(avg_score):,}점")
        
        with col3:
            max_score = max(get_skill_score(r) for r in st.session_state.players.values())
            min_score = min(get_skill_score(r) for r in st.session_state.players.values())
            st.metric("점수 범위", f"{max_score - min_score:,}점")
    else:
        st.info("통계를 보려면 최소 2명 이상의 플레이어와 게임 기록이 필요합니다.")

# 페이지 하단 정보
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: gray;'>
    TrueSkill™ ranking system by Microsoft Research<br>
    보드게임 점수 관리 시스템 v1.0
    </div>
    """,
    unsafe_allow_html=True
)
