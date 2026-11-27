import random
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st


# 한글 폰트 설정
def set_font():
  for name in [
      'Malgun Gothic',
      'AppleGothic',
      'NanumGothic',
      'Noto Sans CJK KR',
      'DejaVu Sans',
  ]:
    if name in {f.name for f in fm.fontManager.ttflist}:
      plt.rcParams['font.family'] = name
      break
  plt.rcParams['axes.unicode_minus'] = False


set_font()
st.set_page_config(page_title='개인 맞춤형 식단 추천 프로그램', layout='wide')
st.title('개인 맞춤형 식단 추천 프로그램')

# CSV 파일 업로더 및 미리보기
uploaded_file = st.file_uploader('CSV 파일 업로드', type=['csv'])

if uploaded_file is not None:
  df = pd.read_csv(uploaded_file)
  st.subheader('데이터 미리보기')
  st.dataframe(df.head(10), use_container_width=True)

  # 건강상태, 건강목표 복수선택 및 가격범위 설정
  st.subheader('조건 설정')
  c1, c2, c3 = st.columns(3)
  with c1:
    health_status = st.multiselect(
        '현재 건강상태 (복수선택 가능)',
        ['고혈압', '변비', '비만', '당뇨'],
        default=['고혈압'],
    )
  with c2:
    health_goal = st.multiselect(
        '건강목표 (복수선택 가능)',
        ['체중감량', '쾌변', '혈압 낮추기', '혈당 낮추기'],
        default=['혈압 낮추기'],
    )
  with c3:
    price_range = st.slider(
        '희망 가격범위 (원)', 5000, 50000, (5000, 30000), step=1000
    )

  # 한 끼 최대 1000kcal 이하로 200개 식단 생성
  @st.cache_data
  def generate_meals(data: pd.DataFrame) -> pd.DataFrame:
    random.seed(42)
    grains = data[data['식품군'] == '곡류'].to_dict('records')
    proteins = data[data['식품군'].isin(['단백질', '콩류'])].to_dict('records')
    veggies = data[data['식품군'] == '채소'].to_dict('records')
    extras = data[
        data['식품군'].isin(['과일', '견과·씨앗', '유제품', '기타'])
    ].to_dict('records')

    profiles = [
        (
            '고혈압',
            '혈압 낮추기',
            '저나트륨 및 칼륨·불포화지방산 중심 구성으로 혈압 완화에 도움',
        ),
        (
            '변비',
            '쾌변',
            '식이섬유가 풍부한 곡류·채소 조합으로 장운동과 배변 활동에 도움',
        ),
        (
            '비만',
            '체중감량',
            '고단백·적정 열량 구성으로 포만감 유지 및 체중 조절에 도움',
        ),
        (
            '당뇨',
            '혈당 낮추기',
            '정제 탄수화물을 줄이고 식이섬유·단백질을 더해 혈당 급상승 완화에 도움',
        ),
    ]

    rows = []
    for idx in range(1, 201):
      status, goal, effect_base = profiles[(idx - 1) % 4]

      # 건강상태에 맞는 식품 풀 필터링
      if status == '고혈압':
        g_pool = [x for x in grains if x['나트륨수준'] != '많음'] or grains
        p_pool = [x for x in proteins if x['나트륨수준'] != '많음'] or proteins
        v_pool = [x for x in veggies if x['나트륨수준'] == '적음'] or veggies
      elif status == '변비':
        g_pool = [
            x for x in grains if x['식이섬유수준'] in ['보통', '풍부']
        ] or grains
        p_pool = proteins
        v_pool = [
            x for x in veggies if x['식이섬유수준'] in ['보통', '풍부']
        ] or veggies
      elif status == '비만':
        g_pool = [x for x in grains if x['열량_kcal_100g'] <= 360] or grains
        p_pool = [x for x in proteins if x['지방_g_100g'] <= 10.0] or proteins
        v_pool = veggies
      else:
        g_pool = [
            x
            for x in grains
            if x['식품명'] != '백미(생쌀)' and x['식이섬유수준'] != '적음'
        ] or grains
        p_pool = proteins
        v_pool = veggies

      g, p, v, e = (
          random.choice(g_pool),
          random.choice(p_pool),
          random.choice(v_pool),
          random.choice(extras),
      )
      w_g = random.choice([0.8, 1.0, 1.2, 1.5])
      w_p = random.choice([1.0, 1.2, 1.5, 1.8])
      w_v = random.choice([1.0, 1.5, 2.0])
      w_e = (
          random.choice([0.2, 0.4, 0.6])
          if e['열량_kcal_100g'] >= 300
          else random.choice([0.5, 0.8, 1.0])
      )

      weights = [w_g, w_p, w_v, w_e]
      items = [g, p, v, e]
      kcal = sum(it['열량_kcal_100g'] * w for it, w in zip(items, weights))

      # 한 끼 열량 1000kcal 상한 보정
      if kcal > 1000.0:
        ratio = 1000.0 / kcal
        weights = [w * ratio for w in weights]
        kcal = 1000.0

      carb = sum(it['탄수화물_g_100g'] * w for it, w in zip(items, weights))
      prot = sum(it['단백질_g_100g'] * w for it, w in zip(items, weights))
      fat = sum(it['지방_g_100g'] * w for it, w in zip(items, weights))
      fiber = sum(it['식이섬유_g_100g'] * w for it, w in zip(items, weights))
      sodium = sum(it['나트륨_mg_100g'] * w for it, w in zip(items, weights))
      price = max(
          5000,
          min(
              50000,
              int(sum(it['가격_원_100g'] * w for it, w in zip(items, weights))),
          ),
      )

      grams = [int(round(w * 100)) for w in weights]
      rows.append({
          '식단명': (
              f"[{idx:03d}] {g['식품명']} + {p['식품명']} + {v['식품명']} +"
              f" {e['식품명']}"
          ),
          '추천 건강상태': status,
          '추천 건강목표': goal,
          '총 열량(kcal)': round(kcal, 1),
          '가격(원)': price,
          '탄수화물(g)': round(carb, 1),
          '단백질(g)': round(prot, 1),
          '지방(g)': round(fat, 1),
          '식이섬유(g)': round(fiber, 1),
          '나트륨(mg)': round(sodium, 1),
          '효능설명': (
              f'{effect_base}. 식이섬유 {fiber:.1f}g, 나트륨'
              f" {sodium:.0f}mg 함유 ({status} / {goal})."
          ),
          '레시피': (
              f"1. {g['식품명']} {grams[0]}g, {v['식품명']} {grams[2]}g,"
              f" {e['식품명']} {grams[3]}g 손질\n"
              f"2. {p['식품명']} {grams[1]}g을 기름 적게 써서 굽거나 삶기\n"
              '3. 곡류·단백질·채소·곁들임을 한 접시에 담아 완성'
          ),
      })
    return pd.DataFrame(rows)

  meals_df = generate_meals(df)

  # 복수선택 조건 필터링
  status_cond = (
      meals_df['추천 건강상태'].isin(health_status) if health_status else True
  )
  goal_cond = meals_df['추천 건강목표'].isin(health_goal) if health_goal else True
  price_cond = (meals_df['가격(원)'] >= price_range[0]) & (
      meals_df['가격(원)'] <= price_range[1]
  )

  filtered_df = meals_df[status_cond & goal_cond & price_cond]
  if filtered_df.empty:
    filtered_df = meals_df[(status_cond | goal_cond) & price_cond]

  st.subheader(f'추천 식단 목록 ({len(filtered_df)}개)')

  if filtered_df.empty:
    st.warning('조건에 맞는 식단이 없습니다. 선택 항목이나 가격 범위를 조정하세요.')
  else:
    st.dataframe(
        filtered_df[
            ['식단명', '총 열량(kcal)', '추천 건강상태', '추천 건강목표', '가격(원)']
        ],
        use_container_width=True,
        hide_index=True,
    )

    # 선택한 식단 상세 보기
    selected_name = st.selectbox(
        '식단 선택', filtered_df['식단명'].tolist()
    )
    meal = filtered_df[filtered_df['식단명'] == selected_name].iloc[0]

    col_l, col_r = st.columns([1, 1.3])
    with col_l:
      st.markdown('#### 영양성분 도넛 그래프')
      st.write(
          f"**총 열량:** {meal['총 열량(kcal)']} kcal | **가격:**"
          f" {meal['가격(원)']:,}원"
      )

      # 도넛 띠 위에 영양소명과 비율을 함께 표시 (바깥 라벨 숨김)
      names = ['탄수화물', '단백질', '지방']
      vals = [
          max(0.0, float(meal['탄수화물(g)'])),
          max(0.0, float(meal['단백질(g)'])),
          max(0.0, float(meal['지방(g)'])),
      ]
      total_v = sum(vals)

      def make_autopct(values):
        def inner_pct(pct):
          idx = min(range(len(values)), key=lambda i: abs((values[i] / total_v * 100) - pct)) if total_v > 0 else 0
          return f'{names[idx]}\n{pct:.1f}%'
        return inner_pct

      fig, ax = plt.subplots(figsize=(4.5, 4.5))
      if total_v > 0:
        _, _, autotexts = ax.pie(
            vals,
            labels=['', '', ''],
            autopct=make_autopct(vals),
            pctdistance=0.79,
            startangle=90,
            colors=['#FF6B6B', '#74C0FC', '#FFF3BF'],
            wedgeprops={'width': 0.42, 'edgecolor': 'white'},
        )
        for t in autotexts:
          t.set_fontsize(8.5)
          t.set_fontweight('semibold')
          t.set_color('#222222')
      ax.set_title(
          '탄수화물 · 단백질 · 지방 비율', fontsize=11, fontweight='semibold'
      )
      ax.axis('equal')
      st.pyplot(fig)
      plt.close(fig)

      st.write(
          f"탄수화물: {meal['탄수화물(g)']}g / 단백질: {meal['단백질(g)']}g /"
          f" 지방: {meal['지방(g)']}g / 식이섬유: {meal['식이섬유(g)']}g / 나트륨:"
          f" {meal['나트륨(mg)']}mg"
      )

    with col_r:
      st.markdown('#### 식단 효능 설명')
      st.info(meal['효능설명'])
      st.markdown('#### 레시피')
      st.text_area(
          '레시피',
          meal['레시피'],
          height=160,
          disabled=True,
          label_visibility='collapsed',
      )
else:
  st.info('CSV 파일을 업로드하세요.')