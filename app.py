import streamlit as st
import pandas as pd
import pydeck as pdk

from DataIngest import generate_data
from model import FleetOptimizationEngine

st.set_page_config(page_title="Fleet Route Optimizer", layout="wide")

st.title("🚚 Fleet Route & Cluster Optimizer")

st.sidebar.header("Data Source")
data_mode = st.sidebar.radio("Select Data Source", ["Generate Fake Data", "Upload Real Data (CSV)"])

if data_mode == "Generate Fake Data":
    stops_count = st.sidebar.slider("Number of Stops", min_value=5, max_value=20, value=10)
    clt = st.sidebar.number_input("Center Latitude", value=20.00, format="%.4f")
    clg = st.sidebar.number_input("Center Longitude", value=20.00, format="%.4f")
    df_raw = generate_data(stops=stops_count, clt=clt, clg=clg)
else:
    uploaded_file = st.sidebar.file_uploader("Upload CSV File", type=["csv"])
    if uploaded_file is not None:
        df_raw = pd.read_csv(uploaded_file)
    else:
        df_raw = None

st.sidebar.header("Configuration")
capacity = st.sidebar.number_input("Vehicle Capacity", min_value=1, value=25)
num_vehicles = st.sidebar.number_input("Target Vehicles (K)", min_value=1, value=3)
min_ratio = st.sidebar.slider("Min Vehicle Load Ratio", min_value=0.0, max_value=0.9, value=0.1, step=0.05)

depot_lat = st.sidebar.number_input("Depot Latitude", value=20.00, format="%.4f")
depot_lon = st.sidebar.number_input("Depot Longitude", value=20.00, format="%.4f")

if df_raw is not None:
    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("Data Preview")
        st.dataframe(df_raw, height=300)

        if st.button("Optimize Routes", type="primary"):
            with st.spinner("Processing optimization model..."):
                try:
                    engine = FleetOptimizationEngine(
                        raw_data=df_raw,
                        capacity=capacity,
                        num_vehicles=num_vehicles,
                        depot_coords=(depot_lat, depot_lon),
                        min_capacity_ratio=min_ratio
)
                    dispatch_plan = engine.optimize_routes()
                    st.session_state["dispatch_plan"] = dispatch_plan
                except Exception as e:
                    st.error(f"Error during optimization: {str(e)}")

    with col2:
        st.subheader("Route Visualization")
        if "dispatch_plan" in st.session_state:
            plan = st.session_state["dispatch_plan"]
            
            st.metric("Total Fleet Distance (km)", f"{plan['summary']['total_fleet_distance_km']} km")
            
            colors = [
                [255, 99, 132], [54, 162, 235], [255, 206, 86],
                [75, 192, 192], [153, 102, 255], [255, 159, 64]
            ]

            map_data = []
            path_data = []

            for idx, (v_id, r_info) in enumerate(plan["routes"].items()):
                color = colors[idx % len(colors)]
                ordered_df = r_info["ordered_stops_df"].copy()
                ordered_df["vehicle"] = v_id
                ordered_df["color"] = [color] * len(ordered_df)
                map_data.append(ordered_df)

                path = ordered_df[["long", "lat"]].values.tolist()
                path_data.append({"path": path, "color": color, "vehicle": v_id})

            combined_df = pd.concat(map_data, ignore_index=True)

            scatter_layer = pdk.Layer(
                "ScatterplotLayer",
                combined_df,
                get_position=["long", "lat"],
                get_color="color",
                get_radius=200,
                pickable=True
            )

            path_layer = pdk.Layer(
                "PathLayer",
                path_data,
                get_path="path",
                get_color="color",
                get_width=5,
                width_min_pixels=3
            )

            view_state = pdk.ViewState(
                latitude=combined_df["lat"].mean(),
                longitude=combined_df["long"].mean(),
                zoom=10
            )

            st.pydeck_chart(pdk.Deck(
                layers=[scatter_layer, path_layer],
                initial_view_state=view_state,
                tooltip={"text": "{name}\nVehicle: {vehicle}\nDemand: {demand}"}
            ))

            summary = []
            for v_id, r_info in plan["routes"].items():
                summary.append({
                    "Vehicle": v_id,
                    "Total Demand": f"{r_info['total_demand']} / {r_info['capacity_limit']}",
                    "Distance (km)": r_info["route_distance_km"],
                    "Stops Count": len(r_info["ordered_stops_df"])
                })
            st.dataframe(pd.DataFrame(summary))
else:
    st.info("Please upload a CSV file to proceed.")