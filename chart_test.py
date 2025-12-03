import pandas as pd
import altair as alt

rows = [
    {'day':'2025-12-03','max':21,'min':15},
    {'day':'2025-12-04','max':21,'min':14},
]
df_fore = pd.DataFrame(rows)
df_melt = df_fore.reset_index().melt(id_vars=['index','day'], value_vars=['max','min'], var_name='series', value_name='temperature')
chart = alt.Chart(df_melt).mark_line(point=True).encode(
    x=alt.X('index:O', title='Day'),
    y=alt.Y('temperature:Q', title='Temperature (°C)'),
    color=alt.Color('series:N', title='Series'),
    tooltip=['index','series','temperature']
).properties(height=360)

try:
    d = chart.to_dict()
    print('chart to_dict OK')
except Exception as e:
    print('chart to_dict ERROR', e)
    raise
