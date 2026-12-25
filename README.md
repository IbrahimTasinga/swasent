# SwaSent Streamlit

Programu ya Streamlit inayoongea na huduma ile ile ya model ambayo tovuti ya SwaSent Studio inaitumia (`/predict`, `/learn`, `/retrain`, `/stats`).
Kwa hiyo lebo unazotuma kutoka hapa zinaingia kwenye model moja na ile ya tovuti.

## Kuendesha kwenye kompyuta
    pip install -r requirements.txt
    streamlit run app.py
Kisha weka anwani ya huduma ya model (https://...) na API key upande wa kushoto.
Au nakili `.streamlit/secrets.toml.example` kuwa `.streamlit/secrets.toml` ujaze `SWASENT_ENDPOINT` na `SWASENT_KEY` (usiiweke GitHub).

## Kuweka mtandaoni (Streamlit Community Cloud)
Weka folda hii kwenye GitHub (bila secrets.toml), kisha kwenye Streamlit Cloud: New app > chagua `app.py` > Settings > Secrets > bandika yale mawili.

## Kurasa mbili
- `/` (wazi kwa kila mtu): kujaribu sentensi + kitufe cha kwenda https://swasent.site.je
- `/admin` (nenosiri `APP_PASSWORD`): tabs zote za hapa chini.

## Tabs (ukurasa wa admin)
- Try a sentence: tabiri sentensi moja.
- Batch: pakia CSV, tabiri safu nyingi, pakua matokeo.
- Teach the model: sentensi zenye uhakika mdogo, sahihisha lebo, tuma kwa model (`source = streamlit`), kisha Retrain.
- Model status: `/stats` ya model.
- Your data: pakia CSV ya export ya SwaSent (id,text,label,status,source_label): mgawanyo wa lebo, urefu, maneno, kappa, na kulinganisha model na lebo zako.

## Kujaribu bila huduma halisi
    python dev/mock_service.py      # anwani http://127.0.0.1:8765, key yoyote
