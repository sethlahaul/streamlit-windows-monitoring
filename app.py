import streamlit as st
import psutil
import platform
import time
import datetime
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Page configuration
st.set_page_config(
    page_title="Windows OS Metrics Monitor",
    page_icon="🖥️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for compact layout
st.markdown("""
<style>
    .metric-container {
        background: #f8f9fa;
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
    }
    .stMetric {
        background: white;
        padding: 5px;
        border-radius: 3px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    .block-container {
        padding-top: 1rem;
        padding-bottom: 1rem;
    }
    .stExpander > div:first-child {
        background-color: #e9ecef;
    }
    div[data-testid="metric-container"] {
        background-color: white;
        border: 1px solid #dee2e6;
        padding: 5px;
        border-radius: 5px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state for auto-refresh
if 'auto_refresh' not in st.session_state:
    st.session_state.auto_refresh = False

# Header
st.title("🖥️ Windows OS Metrics Monitor")
st.markdown("Real-time system monitoring dashboard")

# Control panel
col1, col2, col3 = st.columns([1, 1, 4])
with col1:
    if st.button("🔄 Refresh"):
        st.rerun()
with col2:
    auto_refresh = st.checkbox("Auto-refresh (5s)", value=st.session_state.auto_refresh)
    st.session_state.auto_refresh = auto_refresh

# Helper functions
@st.cache_data(ttl=5)
def get_system_info():
    return {
        "System": platform.system(),
        "Node": platform.node(),
        "Release": platform.release(),
        "Version": platform.version(),
        "Machine": platform.machine(),
        "Processor": platform.processor(),
        "Boot Time": datetime.datetime.fromtimestamp(psutil.boot_time()).strftime("%Y-%m-%d %H:%M:%S")
    }

@st.cache_data(ttl=1)
def get_cpu_info():
    cpu_percent = psutil.cpu_percent(interval=1, percpu=True)
    cpu_freq = psutil.cpu_freq()
    cpu_count = psutil.cpu_count()
    cpu_count_logical = psutil.cpu_count(logical=True)
    
    return {
        "cpu_percent_total": psutil.cpu_percent(),
        "cpu_percent_per_core": cpu_percent,
        "cpu_freq_current": cpu_freq.current if cpu_freq else 0,
        "cpu_freq_max": cpu_freq.max if cpu_freq else 0,
        "cpu_count_physical": cpu_count,
        "cpu_count_logical": cpu_count_logical,
        "load_avg": psutil.getloadavg() if hasattr(psutil, 'getloadavg') else [0, 0, 0]
    }

@st.cache_data(ttl=1)
def get_memory_info():
    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()
    
    return {
        "total": memory.total,
        "available": memory.available,
        "percent": memory.percent,
        "used": memory.used,
        "free": memory.free,
        "swap_total": swap.total,
        "swap_used": swap.used,
        "swap_percent": swap.percent
    }

@st.cache_data(ttl=5)
def get_disk_info():
    disk_usage = {}
    disk_io = psutil.disk_io_counters()
    
    for partition in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(partition.mountpoint)
            disk_usage[partition.device] = {
                "mountpoint": partition.mountpoint,
                "fstype": partition.fstype,
                "total": usage.total,
                "used": usage.used,
                "free": usage.free,
                "percent": (usage.used / usage.total) * 100
            }
        except PermissionError:
            continue
    
    return {
        "partitions": disk_usage,
        "io": {
            "read_bytes": disk_io.read_bytes if disk_io else 0,
            "write_bytes": disk_io.write_bytes if disk_io else 0,
            "read_count": disk_io.read_count if disk_io else 0,
            "write_count": disk_io.write_count if disk_io else 0
        }
    }

@st.cache_data(ttl=1)
def get_network_info():
    net_io = psutil.net_io_counters()
    net_connections = len(psutil.net_connections())
    
    return {
        "bytes_sent": net_io.bytes_sent,
        "bytes_recv": net_io.bytes_recv,
        "packets_sent": net_io.packets_sent,
        "packets_recv": net_io.packets_recv,
        "connections": net_connections
    }

def get_top_processes(limit=10):
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'status']):
        try:
            processes.append(proc.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    
    return sorted(processes, key=lambda x: x['cpu_percent'] or 0, reverse=True)[:limit]

def format_bytes(bytes_value):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_value < 1024.0:
            return f"{bytes_value:.1f} {unit}"
        bytes_value /= 1024.0
    return f"{bytes_value:.1f} PB"

# Get all system data
system_info = get_system_info()
cpu_info = get_cpu_info()
memory_info = get_memory_info()
disk_info = get_disk_info()
network_info = get_network_info()
top_processes = get_top_processes()

# System Information Accordion
with st.expander("💻 System Information", expanded=True):
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("System", system_info["System"])
        st.metric("Node", system_info["Node"])
    with col2:
        st.metric("Release", system_info["Release"])
        st.metric("Machine", system_info["Machine"])
    with col3:
        st.metric("Processor", system_info["Processor"][:20] + "..." if len(system_info["Processor"]) > 20 else system_info["Processor"])
        st.metric("Boot Time", system_info["Boot Time"])
    with col4:
        # Calculate uptime on the fly if not in cached data
        if "Uptime" in system_info:
            st.metric("Uptime", system_info["Uptime"])
        else:
            boot_timestamp = psutil.boot_time()
            boot_time = datetime.datetime.fromtimestamp(boot_timestamp)
            uptime = str(datetime.datetime.now() - boot_time).split('.')[0]
            st.metric("Uptime", uptime)

# CPU Metrics Accordion
with st.expander("🔥 CPU Metrics", expanded=True):
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("CPU Usage", f"{cpu_info['cpu_percent_total']:.1f}%")
        st.metric("Physical Cores", cpu_info['cpu_count_physical'])
    with col2:
        st.metric("Current Freq", f"{cpu_info['cpu_freq_current']:.0f} MHz")
        st.metric("Logical Cores", cpu_info['cpu_count_logical'])
    with col3:
        st.metric("Max Freq", f"{cpu_info['cpu_freq_max']:.0f} MHz")
    
    # CPU per-core usage chart
    if len(cpu_info['cpu_percent_per_core']) > 1:
        cpu_df = pd.DataFrame({
            'Core': [f'Core {i}' for i in range(len(cpu_info['cpu_percent_per_core']))],
            'Usage': cpu_info['cpu_percent_per_core']
        })
        
        fig = px.bar(cpu_df, x='Core', y='Usage', title="CPU Usage per Core (%)",
                     color='Usage', color_continuous_scale='Reds')
        fig.update_layout(height=300, margin=dict(l=0, r=0, t=30, b=0))
        st.plotly_chart(fig, width='stretch')

# Memory Metrics Accordion
with st.expander("🧠 Memory Metrics", expanded=True):
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Virtual Memory")
        col1_1, col1_2, col1_3 = st.columns(3)
        with col1_1:
            st.metric("Total", format_bytes(memory_info['total']))
            st.metric("Used", format_bytes(memory_info['used']))
        with col1_2:
            st.metric("Available", format_bytes(memory_info['available']))
            st.metric("Free", format_bytes(memory_info['free']))
        with col1_3:
            st.metric("Usage %", f"{memory_info['percent']:.1f}%")
        
        # Memory usage donut chart
        fig = go.Figure(data=[go.Pie(
            labels=['Used', 'Free'],
            values=[memory_info['used'], memory_info['free']],
            hole=0.4
        )])
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(title="Memory Usage", height=250, margin=dict(l=0, r=0, t=30, b=0))
        st.plotly_chart(fig, width='stretch')
    
    with col2:
        st.subheader("Swap Memory")
        if memory_info['swap_total'] > 0:
            col2_1, col2_2 = st.columns(2)
            with col2_1:
                st.metric("Total", format_bytes(memory_info['swap_total']))
                st.metric("Used", format_bytes(memory_info['swap_used']))
            with col2_2:
                st.metric("Usage %", f"{memory_info['swap_percent']:.1f}%")
            
            # Swap usage chart
            fig = go.Figure(data=[go.Pie(
                labels=['Used', 'Free'],
                values=[memory_info['swap_used'], memory_info['swap_total'] - memory_info['swap_used']],
                hole=0.4
            )])
            fig.update_traces(textposition='inside', textinfo='percent+label')
            fig.update_layout(title="Swap Usage", height=250, margin=dict(l=0, r=0, t=30, b=0))
            st.plotly_chart(fig, width='stretch')
        else:
            st.info("No swap memory configured")

# Disk Metrics Accordion
with st.expander("💾 Disk Metrics", expanded=True):
    if disk_info['partitions']:
        # Disk usage per partition
        partitions_data = []
        for device, info in disk_info['partitions'].items():
            partitions_data.append({
                'Device': device,
                'Mount Point': info['mountpoint'],
                'File System': info['fstype'],
                'Total': format_bytes(info['total']),
                'Used': format_bytes(info['used']),
                'Free': format_bytes(info['free']),
                'Usage %': f"{info['percent']:.1f}%"
            })
        
        df = pd.DataFrame(partitions_data)
        st.dataframe(df, width='stretch', hide_index=True, height=150)
        
        # Disk usage chart
        usage_data = [(device, info['used'], info['free']) 
                     for device, info in disk_info['partitions'].items()]
        
        if usage_data:
            devices = [item[0] for item in usage_data]
            used = [item[1] for item in usage_data]
            free = [item[2] for item in usage_data]
            
            fig = go.Figure()
            fig.add_trace(go.Bar(name='Used', x=devices, y=used))
            fig.add_trace(go.Bar(name='Free', x=devices, y=free))
            fig.update_layout(barmode='stack', title="Disk Usage by Partition",
                            height=300, margin=dict(l=0, r=0, t=30, b=0))
            st.plotly_chart(fig, width='stretch')
    
    # Disk I/O metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Read Bytes", format_bytes(disk_info['io']['read_bytes']))
    with col2:
        st.metric("Write Bytes", format_bytes(disk_info['io']['write_bytes']))
    with col3:
        st.metric("Read Count", f"{disk_info['io']['read_count']:,}")
    with col4:
        st.metric("Write Count", f"{disk_info['io']['write_count']:,}")

# Network Metrics Accordion
with st.expander("🌐 Network Metrics", expanded=True):
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Bytes Sent", format_bytes(network_info['bytes_sent']))
        st.metric("Packets Sent", f"{network_info['packets_sent']:,}")
    with col2:
        st.metric("Bytes Received", format_bytes(network_info['bytes_recv']))
        st.metric("Packets Received", f"{network_info['packets_recv']:,}")
    with col3:
        st.metric("Active Connections", network_info['connections'])
    
    # Network I/O chart
    network_data = pd.DataFrame({
        'Direction': ['Sent', 'Received'],
        'Bytes': [network_info['bytes_sent'], network_info['bytes_recv']],
        'Packets': [network_info['packets_sent'], network_info['packets_recv']]
    })
    
    fig = make_subplots(rows=1, cols=2, subplot_titles=('Bytes', 'Packets'))
    fig.add_trace(go.Bar(x=network_data['Direction'], y=network_data['Bytes'], name='Bytes'), row=1, col=1)
    fig.add_trace(go.Bar(x=network_data['Direction'], y=network_data['Packets'], name='Packets'), row=1, col=2)
    fig.update_layout(title="Network I/O", height=300, margin=dict(l=0, r=0, t=50, b=0))
    st.plotly_chart(fig, width='stretch')

# Process Metrics Accordion
with st.expander("⚙️ Top Processes", expanded=True):
    if top_processes:
        # Create a clean dataframe
        process_data = []
        for proc in top_processes:
            process_data.append({
                'PID': proc['pid'],
                'Name': proc['name'][:30] if proc['name'] else 'Unknown',  # Truncate long names
                'CPU %': round(proc['cpu_percent'], 1) if proc['cpu_percent'] else 0.0,
                'Memory %': round(proc['memory_percent'], 1) if proc['memory_percent'] else 0.0,
                'Status': proc['status'] if proc['status'] else 'Unknown'
            })
        
        process_df = pd.DataFrame(process_data)
        
        # Display the dataframe
        st.dataframe(
            process_df,
            width='stretch',
            hide_index=True,
            height=300,
            column_config={
                "PID": st.column_config.NumberColumn("PID", format="%d"),
                "Name": st.column_config.TextColumn("Process Name", width="medium"),
                "CPU %": st.column_config.ProgressColumn("CPU %", min_value=0, max_value=100, format="%.1f%%"),
                "Memory %": st.column_config.ProgressColumn("Memory %", min_value=0, max_value=10, format="%.1f%%"),
                "Status": st.column_config.TextColumn("Status", width="small")
            }
        )
        
        # Top processes CPU usage chart
        top_5_cpu = process_df.head(5)
        if not top_5_cpu.empty and top_5_cpu['CPU %'].max() > 0:
            fig = px.bar(
                top_5_cpu, 
                x='Name', 
                y='CPU %', 
                title='Top 5 Processes by CPU Usage',
                text='CPU %'
            )
            fig.update_traces(texttemplate='%{text}%', textposition='outside')
            fig.update_layout(height=300, margin=dict(l=0, r=0, t=30, b=0))
            fig.update_xaxes(tickangle=45)
            st.plotly_chart(fig, width='stretch')
        else:
            st.info("No processes with significant CPU usage to display")
    else:
        st.warning("Unable to retrieve process information")

# Auto-refresh functionality
if st.session_state.auto_refresh:
    time.sleep(5)
    st.rerun()

# Footer
st.markdown("---")
st.markdown(f"Last updated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")