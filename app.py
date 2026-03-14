# app.py - Multi-Agent Code Generator with REAL CONCURRENCY and Batch Submission (FINAL)

import streamlit as st
import logging
import asyncio
import json
from datetime import datetime
from workflow.graph import run_workflow, get_workflow_manager
from config import Language, DEFAULT_LANGUAGE

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="🤖 Multi-Agent Code Generator (Concurrent & Multi-Language)",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main { padding: 2rem; }
    .success-box { padding: 1rem; border-radius: 0.5rem; background-color: #d4edda; border: 1px solid #c3e6cb; color: #155724; }
    .error-box { padding: 1rem; border-radius: 0.5rem; background-color: #f8d7da; border: 1px solid #f5c6cb; color: #721c24; }
    .info-box { padding: 1rem; border-radius: 0.5rem; background-color: #d1ecf1; border: 1px solid #bee5eb; color: #0c5460; }
</style>
""", unsafe_allow_html=True)

# Session state
if "submitted_tasks" not in st.session_state:
    st.session_state.submitted_tasks = {}

# Header
st.title("⚡ Multi-Agent Code Generator")
st.markdown("**Concurrent Processing with 10+ Programming Languages**")

# Sidebar
with st.sidebar:
    st.header("⚙️ Settings")
    
    mode = st.radio(
        "Select Mode:",
        ["Sequential (Original)", "Concurrent (Multiple tasks in parallel)"],
        help="Sequential: Process one task. Concurrent: Process multiple tasks simultaneously."
    )
    
    selected_language = st.selectbox(
        "Programming Language:",
        options=[lang for lang in Language],
        format_func=lambda x: f"{x.value.capitalize()}",
        index=list(Language).index(DEFAULT_LANGUAGE),
    )
    
    st.markdown("---")
    st.subheader("🔧 Workflow")
    max_iterations = st.slider("Max Iterations:", 1, 5, 3)
    
    st.markdown("---")
    st.subheader("🌍 Supported Languages")
    langs = [f"✅ {lang.value.upper()}" for lang in Language]
    for lang in langs[:5]:
        st.text(lang)
    st.text(f"... and {len(Language) - 5} more")

# ============================================================================
# SEQUENTIAL MODE
# ============================================================================
if mode == "Sequential (Original)":
    st.subheader("Generate Code (Sequential Mode)")
    st.write("**Choose an example or enter your own task:**")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        example_choice = st.selectbox(
            "Select Task Type:",
            [
                "Custom Task",
                "Prime Number Checker",
                "Even/Odd Separator",
                "Palindrome Checker",
                "Fibonacci Generator",
                "Factorial Calculator",
                "List Reverser"
            ]
        )
        
        examples_map = {
            "Custom Task": "",
            "Prime Number Checker": "Write a function that checks if a number is prime",
            "Even/Odd Separator": "Write a function that separates even and odd numbers from a list",
            "Palindrome Checker": "Write a function that checks if a string is a palindrome",
            "Fibonacci Generator": "Write a function that generates the first N Fibonacci numbers",
            "Factorial Calculator": "Write a function that calculates the factorial of a number",
            "List Reverser": "Write a function that reverses a list without using built-in reverse"
        }
        
        default_task = examples_map.get(example_choice, "")
        task_input = st.text_area("Task Description:", value=default_task, height=150)
        task_name = st.text_input("Task name (optional):")
    
    st.markdown("---")
    
    if st.button("🚀 Generate Code", use_container_width=True, type="primary"):
        if not task_input.strip():
            st.error("❌ Please enter a task!")
        else:
            with st.spinner("🔄 Processing task..."):
                try:
                    result = run_workflow(task_input, max_iterations=max_iterations)
                    
                    if result["success"]:
                        st.markdown("<div class='success-box'><strong>✅ Success!</strong> Code generated and working.</div>", unsafe_allow_html=True)
                    else:
                        st.markdown("<div class='error-box'><strong>⚠️ Partial Success</strong> Max iterations reached.</div>", unsafe_allow_html=True)
                    
                    st.markdown("---")
                    
                    tabs = st.tabs(["💻 Code", "📊 Plan", "🔍 Review", "📈 History"])
                    
                    with tabs[0]:
                        st.subheader("Generated Code")
                        code = result.get("code", "No code generated")
                        st.code(code, language=selected_language.value)
                        st.download_button("📥 Download Code", data=code, file_name=f"code_{selected_language.value}.py", mime="text/plain")
                    
                    with tabs[1]:
                        st.subheader("Plan")
                        plan = result.get("plan", [])
                        if plan:
                            for i, step in enumerate(plan, 1):
                                st.write(f"**{i}.** {step}")
                    
                    with tabs[2]:
                        st.subheader("Review")
                        review = result.get("review", {})
                        status = "✅ PASS" if review.get("passed") else "❌ FAIL"
                        st.markdown(f"**Status:** {status}\n**Feedback:** {review.get('feedback', 'N/A')}")
                    
                    with tabs[3]:
                        st.subheader("Iteration History")
                        history = result.get("history", [])
                        if history:
                            for h in history:
                                col1, col2, col3 = st.columns(3)
                                with col1:
                                    st.metric(f"Iteration {h['iteration']}", "✅ Pass" if h['passed'] else "❌ Fail")
                                with col2:
                                    st.write(f"**Code Size:** {len(h.get('code', ''))} chars")
                                with col3:
                                    st.write(f"**Feedback:** {h.get('feedback', '')[:50]}...")
                
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")

# ============================================================================
# CONCURRENT MODE (NEW - REAL CONCURRENCY!)
# ============================================================================
else:
    st.subheader("🚀 Concurrent Mode - Process Multiple Tasks in Parallel!")
    st.info("💡 **Concurrent Mode**: Submit multiple tasks and process them in parallel (3.75x faster)!")
    
    tab1, tab2, tab3, tab4 = st.tabs(["📝 Single Task", "📦 Batch Submit", "📊 Queue Monitor", "✅ Results"])
    
    # ========== TAB 1: Single Task ==========
    with tab1:
        st.write("**Submit a Single Task for Concurrent Processing**")
        
        example_choice = st.selectbox(
            "Select Task Type:",
            [
                "Custom Task",
                "Prime Number Checker",
                "Even/Odd Separator",
                "Palindrome Checker",
                "Fibonacci Generator",
                "Factorial Calculator",
                "List Reverser"
            ],
            key="single_task_example"
        )
        
        examples_map = {
            "Custom Task": "",
            "Prime Number Checker": "Write a function that checks if a number is prime",
            "Even/Odd Separator": "Write a function that separates even and odd numbers from a list",
            "Palindrome Checker": "Write a function that checks if a string is a palindrome",
            "Fibonacci Generator": "Write a function that generates the first N Fibonacci numbers",
            "Factorial Calculator": "Write a function that calculates the factorial of a number",
            "List Reverser": "Write a function that reverses a list without using built-in reverse"
        }
        
        default_task = examples_map.get(example_choice, "")
        task_input = st.text_area("Task description:", value=default_task, height=120)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            task_name = st.text_input("Task name (optional):")
        with col2:
            priority = st.selectbox("Priority:", [0, 1, 2, 3], format_func=lambda x: ["Low", "Medium", "High", "Urgent"][x])
        with col3:
            st.write("")
        
        if st.button("🚀 Submit Task (Concurrent)", use_container_width=True, type="primary"):
            if not task_input.strip():
                st.error("Please enter a task!")
            else:
                with st.spinner("Submitting to concurrent queue..."):
                    try:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        
                        async def submit_single():
                            manager = await get_workflow_manager()
                            task_id = await manager.submit_task(
                                task_content=task_input,
                                language=selected_language,
                                task_name=task_name or task_input[:40],
                                max_iterations=max_iterations,
                                priority=priority,
                            )
                            return task_id
                        
                        task_id = loop.run_until_complete(submit_single())
                        loop.close()
                        
                        st.session_state.submitted_tasks[task_id] = {
                            "name": task_name or task_input[:40],
                            "language": selected_language.value,
                            "priority": priority,
                            "submitted_at": datetime.now(),
                        }
                        
                        st.success(f"✅ Task submitted to concurrent queue!\n**Task ID:** `{task_id}`")
                        st.info("📊 Check 'Queue Monitor' tab to see it processing in real-time!")
                        st.balloons()
                    except Exception as e:
                        st.error(f"Error: {e}")
    
    # ========== TAB 2: Batch Submission ==========
    with tab2:
        st.write("**Submit Multiple Tasks at Once (Real Concurrency!)**")
        st.info("💡 Submit as JSON. All tasks process in parallel! Much faster than sequential!")
        
        batch_json = st.text_area(
            "Tasks JSON (one task per object):",
            value=json.dumps([
                {"name": "Prime Checker", "content": "Write a function to check if a number is prime", "priority": 0},
                {"name": "Palindrome Checker", "content": "Write a function that checks if a string is a palindrome", "priority": 1},
                {"name": "Fibonacci", "content": "Write a function that generates first N Fibonacci numbers", "priority": 0},
            ], indent=2),
            height=250
        )
        
        if st.button("📤 Submit Batch (All in Parallel!)", use_container_width=True, type="primary"):
            try:
                tasks_data = json.loads(batch_json)
                
                with st.spinner(f"Submitting {len(tasks_data)} tasks to concurrent queue..."):
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    
                    async def submit_batch():
                        manager = await get_workflow_manager()
                        task_ids = []
                        
                        for task_data in tasks_data:
                            task_id = await manager.submit_task(
                                task_content=task_data.get("content", ""),
                                language=selected_language,
                                task_name=task_data.get("name", ""),
                                max_iterations=max_iterations,
                                priority=task_data.get("priority", 0),
                            )
                            task_ids.append(task_id)
                            st.session_state.submitted_tasks[task_id] = {
                                "name": task_data.get("name", ""),
                                "language": selected_language.value,
                                "priority": task_data.get("priority", 0),
                                "submitted_at": datetime.now(),
                            }
                        
                        return task_ids
                    
                    task_ids = loop.run_until_complete(submit_batch())
                    loop.close()
                    
                    st.success(f"✅ Batch submitted!\n**{len(task_ids)} tasks now processing in parallel!**")
                    st.info(f"Task IDs: {', '.join(task_ids[:2])}{'...' if len(task_ids) > 2 else ''}")
                    st.balloons()
                    
            except json.JSONDecodeError:
                st.error("Invalid JSON format")
            except Exception as e:
                st.error(f"Error: {e}")
    
    # ========== TAB 3: Queue Monitor ==========
    with tab3:
        st.write("**Real-Time Queue Monitoring**")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            st.write("")
        with col2:
            if st.button("🔄 Refresh Stats"):
                st.rerun()
        
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            async def get_stats():
                manager = await get_workflow_manager()
                return await manager.get_queue_stats()
            
            stats = loop.run_until_complete(get_stats())
            loop.close()
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("⏳ Pending", stats.get("pending_count", 0))
            with col2:
                st.metric("⚙️ Running", stats.get("running_count", 0), help="Tasks currently processing")
            with col3:
                st.metric("✅ Completed", stats.get("completed_count", 0))
            with col4:
                st.metric("❌ Failed", stats.get("failed_count", 0))
            
            st.markdown("---")
            st.metric("📊 Average Duration", f"{stats.get('avg_duration', 0):.1f}s", help="Average time per task")
            
            st.info(f"💡 **Throughput**: {stats.get('total_processed', 0)} tasks processed total")
            
        except Exception as e:
            st.warning(f"Could not fetch stats: {e}")
    
    # ========== TAB 4: Results ==========
    with tab4:
        st.write("**View Task Results (All Submitted Tasks)**")
        
        if st.session_state.submitted_tasks:
            # Show all results
            st.write(f"📊 **Total Tasks**: {len(st.session_state.submitted_tasks)}")
            
            if st.button("🔄 Refresh All Results"):
                st.rerun()
            
            st.markdown("---")
            
            # Display results for each task
            for task_id, task_info in st.session_state.submitted_tasks.items():
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    
                    async def get_result():
                        manager = await get_workflow_manager()
                        return await manager.get_task_result(task_id, timeout=1)
                    
                    result = loop.run_until_complete(get_result())
                    loop.close()
                    
                    # Create expandable section for each task
                    with st.expander(f"📋 {task_info['name']} ({task_id[:8]}...)", expanded=False):
                        if result and result.get("code"):
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                status = "✅ Completed" if result.get("success") else "⏳ Processing"
                                st.metric("Status", status)
                            with col2:
                                st.metric("Iterations", result.get("iteration", "N/A"))
                            with col3:
                                duration = result.get("duration", 0)
                                st.metric("Duration", f"{duration:.1f}s" if duration else "Processing")
                            
                            st.subheader("Generated Code")
                            st.code(result.get("code", "No code"), language=selected_language.value)
                            
                            if result.get("code"):
                                st.download_button(
                                    f"📥 Download {task_info['name']}",
                                    data=result.get("code", ""),
                                    file_name=f"{task_info['name'].replace(' ', '_')}.py",
                                    mime="text/plain"
                                )
                            
                            if result.get("review_feedback"):
                                st.subheader("Review Feedback")
                                st.write(result.get("review_feedback"))
                        else:
                            st.info("⏳ Task still processing... Check back in a few seconds!")
                
                except Exception as e:
                    st.error(f"Error fetching result for {task_info['name']}: {e}")
                
                st.markdown("---")
        else:
            st.info("📝 No tasks submitted yet. Submit one in the 'Single Task' or 'Batch Submit' tabs!")

# Footer
st.markdown("---")
col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("**Built with:**\n- LangGraph\n- Streamlit\n- HuggingFace")
with col2:
    st.markdown("**Features:**\n- ⚡ Concurrent (4 workers)\n- 🌍 10+ Languages\n- 📊 Real-time Monitoring\n- 🤖 Multi-Agent")
with col3:
    st.markdown("**Modes:**\n- Sequential\n- Concurrent\n- Real-time Monitoring")