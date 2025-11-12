#!/usr/bin/env python3
"""
Convert Terraform HCL dashboard configuration to Datadog JSON format
Uses python-hcl2 library to parse HCL properly
"""

import json
import hcl2
import sys

def convert_tf_to_datadog_json(tf_file_path, output_file_path):
    """Parse Terraform HCL and convert to Datadog dashboard JSON"""
    
    print(f"Reading Terraform file: {tf_file_path}")
    
    with open(tf_file_path, 'r', encoding='utf-8') as f:
        hcl_content = hcl2.load(f)
    
    # Extract the dashboard resource
    resources = hcl_content.get('resource', [])
    dashboard_resource = None
    
    for resource in resources:
        if 'datadog_dashboard' in resource:
            dashboard_resource = resource['datadog_dashboard']
            break
    
    if not dashboard_resource:
        print("Error: No datadog_dashboard resource found")
        return False
    
    # Get the first dashboard (should be 'iis_dashboard')
    dashboard_name = list(dashboard_resource.keys())[0]
    dashboard_config = dashboard_resource[dashboard_name]
    
    print(f"Found dashboard: {dashboard_name}")
    print(f"Title: {dashboard_config.get('title', 'N/A')}")
    
    # Build Datadog JSON structure
    datadog_json = {
        "title": dashboard_config.get('title', ''),
        "description": dashboard_config.get('description', ''),
        "widgets": [],
        "template_variables": [],
        "layout_type": dashboard_config.get('layout_type', 'ordered'),
        "notify_list": [],
        "template_variable_presets": [],
        "reflow_type": dashboard_config.get('reflow_type', 'fixed'),
        "pause_auto_refresh": False
    }
    
    # Convert template variables
    template_vars = dashboard_config.get('template_variable', [])
    for tv in template_vars:
        datadog_json["template_variables"].append({
            "name": tv.get('name', ''),
            "prefix": tv.get('prefix', ''),
            "available_values": [],
            "default": tv.get('default', '*')
        })
    
    print(f"Template variables: {len(datadog_json['template_variables'])}")
    
    # Convert template variable presets
    presets = dashboard_config.get('template_variable_preset', [])
    for preset in presets:
        preset_obj = {
            "name": preset.get('name', ''),
            "template_variables": []
        }
        
        preset_tvs = preset.get('template_variable', [])
        for ptv in preset_tvs:
            preset_obj["template_variables"].append({
                "name": ptv.get('name', ''),
                "value": ptv.get('value', '')
            })
        
        datadog_json["template_variable_presets"].append(preset_obj)
    
    print(f"Template variable presets: {len(datadog_json['template_variable_presets'])}")
    
    # Convert widgets
    widgets = dashboard_config.get('widget', [])
    widget_id_counter = 7184651596701828
    
    for widget in widgets:
        widget_obj = {
            "id": widget_id_counter,
            "definition": {},
            "layout": {}
        }
        widget_id_counter += 1000000
        
        # Extract widget layout
        widget_layout = widget.get('widget_layout', [{}])[0]
        widget_obj["layout"] = {
            "x": widget_layout.get('x', 0),
            "y": widget_layout.get('y', 0),
            "width": widget_layout.get('width', 12),
            "height": widget_layout.get('height', 4)
        }
        
        # Handle group definition
        if 'group_definition' in widget:
            group_def = widget['group_definition'][0]
            widget_obj["definition"] = {
                "title": group_def.get('title', ''),
                "background_color": group_def.get('background_color', 'white'),
                "show_title": group_def.get('show_title', True),
                "type": "group",
                "layout_type": group_def.get('layout_type', 'ordered'),
                "widgets": []
            }
            
            # Process nested widgets
            nested_widgets = group_def.get('widget', [])
            nested_widget_id = widget_id_counter + 1000
            
            for nested_widget in nested_widgets:
                nested_obj = {
                    "id": nested_widget_id,
                    "definition": {},
                    "layout": {}
                }
                nested_widget_id += 1000
                
                # Extract nested widget layout
                nested_layout = nested_widget.get('widget_layout', [{}])[0]
                nested_obj["layout"] = {
                    "x": nested_layout.get('x', 0),
                    "y": nested_layout.get('y', 0),
                    "width": nested_layout.get('width', 12),
                    "height": nested_layout.get('height', 2)
                }
                
                # Handle different widget types
                if 'timeseries_definition' in nested_widget:
                    ts_def = nested_widget['timeseries_definition'][0]
                    nested_obj["definition"] = convert_timeseries(ts_def)
                elif 'query_table_definition' in nested_widget:
                    qt_def = nested_widget['query_table_definition'][0]
                    nested_obj["definition"] = convert_query_table(qt_def)
                elif 'query_value_definition' in nested_widget:
                    qv_def = nested_widget['query_value_definition'][0]
                    nested_obj["definition"] = convert_query_value(qv_def)
                
                widget_obj["definition"]["widgets"].append(nested_obj)
        
        datadog_json["widgets"].append(widget_obj)
    
    print(f"Widgets: {len(datadog_json['widgets'])}")
    
    # Write output
    with open(output_file_path, 'w', encoding='utf-8') as f:
        json.dump(datadog_json, f, indent=2)
    
    print(f"\n✓ Successfully generated: {output_file_path}")
    return True

def convert_timeseries(ts_def):
    """Convert timeseries definition"""
    definition = {
        "title": ts_def.get('title', ''),
        "title_size": ts_def.get('title_size', '16'),
        "title_align": ts_def.get('title_align', 'left'),
        "show_legend": ts_def.get('show_legend', True),
        "legend_layout": ts_def.get('legend_layout', 'auto'),
        "legend_columns": ts_def.get('legend_columns', []),
        "type": "timeseries",
        "requests": []
    }
    
    requests = ts_def.get('request', [])
    for req in requests:
        request_obj = {
            "formulas": [],
            "queries": [],
            "response_format": "timeseries",
            "style": {},
            "display_type": req.get('display_type', 'line')
        }
        
        # Add formulas
        formulas = req.get('formula', [])
        for formula in formulas:
            request_obj["formulas"].append({
                "formula": formula.get('formula_expression', '')
            })
        
        # Add queries
        queries = req.get('query', [])
        for query in queries:
            if 'metric_query' in query:
                mq = query['metric_query'][0]
                request_obj["queries"].append({
                    "data_source": mq.get('data_source', 'metrics'),
                    "name": mq.get('name', 'query1'),
                    "query": mq.get('query', '')
                })
        
        # Add style
        styles = req.get('style', [])
        if styles:
            style = styles[0]
            request_obj["style"] = {
                "palette": style.get('palette', 'dog_classic'),
                "line_type": style.get('line_type', 'solid'),
                "line_width": style.get('line_width', 'normal')
            }
        
        definition["requests"].append(request_obj)
    
    return definition

def convert_query_table(qt_def):
    """Convert query table definition"""
    definition = {
        "title": qt_def.get('title', ''),
        "type": "query_table",
        "requests": []
    }
    
    requests = qt_def.get('request', [])
    for req in requests:
        request_obj = {
            "queries": [],
            "response_format": "scalar",
            "formulas": []
        }
        
        # Add queries
        queries = req.get('query', [])
        for query in queries:
            if 'metric_query' in query:
                mq = query['metric_query'][0]
                request_obj["queries"].append({
                    "aggregator": mq.get('aggregator', 'sum'),
                    "data_source": mq.get('data_source', 'metrics'),
                    "name": mq.get('name', 'query1'),
                    "query": mq.get('query', '')
                })
        
        # Add formulas
        formulas = req.get('formula', [])
        for formula in formulas:
            formula_obj = {
                "alias": formula.get('alias', ''),
                "formula": formula.get('formula_expression', '')
            }
            request_obj["formulas"].append(formula_obj)
        
        # Add sort (if present in HCL)
        sorts = req.get('sort', [])
        if sorts:
            sort = sorts[0]
            sort_obj = {
                "count": sort.get('count', 500),
                "order_by": []
            }
            
            order_bys = sort.get('order_by', [])
            for ob in order_bys:
                sort_obj["order_by"].append({
                    "type": ob.get('type', 'formula'),
                    "index": ob.get('index', 0),
                    "order": ob.get('order', 'desc')
                })
            
            request_obj["sort"] = sort_obj
        else:
            # Default sort if not specified
            request_obj["sort"] = {
                "count": 500,
                "order_by": [{"type": "formula", "index": 0, "order": "desc"}]
            }
        
        definition["requests"].append(request_obj)
    
    return definition

def convert_query_value(qv_def):
    """Convert query value definition"""
    definition = {
        "title": qv_def.get('title', ''),
        "title_size": qv_def.get('title_size', '16'),
        "title_align": qv_def.get('title_align', 'left'),
        "type": "query_value",
        "requests": [],
        "autoscale": qv_def.get('autoscale', True),
        "precision": qv_def.get('precision', 2)
    }
    
    requests = qv_def.get('request', [])
    for req in requests:
        request_obj = {
            "conditional_formats": [],
            "formulas": [],
            "queries": [],
            "response_format": "scalar"
        }
        
        # Add conditional formats
        cond_formats = req.get('conditional_formats', [])
        for cf in cond_formats:
            request_obj["conditional_formats"].append({
                "comparator": cf.get('comparator', '>'),
                "hide_value": cf.get('hide_value', False),
                "palette": cf.get('palette', 'white_on_green'),
                "value": cf.get('value', 0)
            })
        
        # Add formulas
        formulas = req.get('formula', [])
        for formula in formulas:
            request_obj["formulas"].append({
                "formula": formula.get('formula_expression', '')
            })
        
        # Add queries
        queries = req.get('query', [])
        for query in queries:
            if 'metric_query' in query:
                mq = query['metric_query'][0]
                request_obj["queries"].append({
                    "aggregator": mq.get('aggregator', 'sum'),
                    "data_source": mq.get('data_source', 'metrics'),
                    "name": mq.get('name', 'query1'),
                    "query": mq.get('query', '')
                })
        
        definition["requests"].append(request_obj)
    
    return definition

def main():
    if len(sys.argv) < 2:
        print("Usage: python tf_to_datadog_json.py <input_tf_file> [output_json_file]")
        print("\nExample:")
        print("  python tf_to_datadog_json.py dashboard.tf dashboard.json")
        sys.exit(1)
    
    tf_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else tf_file.replace('.tf', '.json')
    
    print("=" * 70)
    print("Terraform HCL to Datadog JSON Converter")
    print("=" * 70)
    print()
    
    try:
        success = convert_tf_to_datadog_json(tf_file, output_file)
        if success:
            print("\n✓ Conversion completed successfully!")
            print(f"\nYou can now import '{output_file}' into Datadog")
            return 0
        else:
            return 1
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
