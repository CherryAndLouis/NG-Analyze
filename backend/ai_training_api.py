"""
AI训练API - 管理训练数据和反馈

功能：
1. 添加训练案例
2. 提交反馈
3. 查看训练数据
4. 导出/导入训练数据
5. 训练统计
"""
from flask import Blueprint, request, jsonify
from models import db, AITrainingCase, AIFeedback, AIKnowledgeBase, AIAnalysisResult
from datetime import datetime
from sqlalchemy import desc, func
import logging

logger = logging.getLogger(__name__)

# 创建蓝图
ai_training_bp = Blueprint('ai_training', __name__, url_prefix='/api/ai_training')

@ai_training_bp.route('/cases', methods=['GET'])
def get_training_cases():
    """获取训练案例列表"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        category = request.args.get('category')
        source = request.args.get('source')
        
        query = AITrainingCase.query
        
        if category:
            query = query.filter_by(correct_category=category)
        if source:
            query = query.filter_by(source=source)
        
        pagination = query.order_by(desc(AITrainingCase.created_at)).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        cases = [{
            'id': case.id,
            'script_name': case.script_name,
            'error_message': case.error_message[:200] if case.error_message else '',
            'natural_language_description': case.natural_language_description,  # 返回自然语言描述
            'correct_category': case.correct_category,
            'correct_reason': case.correct_reason,
            'correct_suggestion': case.correct_suggestion,
            'annotator': case.annotator,
            'annotation_date': case.annotation_date.isoformat() if case.annotation_date else None,
            'source': case.source,
            'confidence': case.confidence,
            'used_count': case.used_count,
            'created_at': case.created_at.isoformat() if case.created_at else None
        } for case in pagination.items]
        
        return jsonify({
            'success': True,
            'cases': cases,
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        })
        
    except Exception as e:
        logger.error(f"获取训练案例失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@ai_training_bp.route('/cases', methods=['POST'])
def add_training_case():
    """添加训练案例"""
    try:
        data = request.json
        
        # 验证必需字段
        required_fields = ['correct_category', 'correct_reason']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'error': f'缺少必需字段: {field}'}), 400
        
        # 创建训练案例
        case = AITrainingCase(
            script_id=data.get('script_id'),
            execution_id=data.get('execution_id'),
            script_name=data.get('script_name'),
            error_message=data.get('error_message'),
            log_excerpt=data.get('log_excerpt'),
            natural_language_description=data.get('natural_language_description'),  # 保存自然语言描述
            correct_category=data['correct_category'],
            correct_reason=data['correct_reason'],
            correct_suggestion=data.get('correct_suggestion'),
            annotator=data.get('annotator', 'system'),
            annotation_date=datetime.now(),
            source=data.get('source', 'manual'),
            confidence=data.get('confidence', 1.0)
        )
        
        db.session.add(case)
        db.session.commit()
        
        logger.info(f"添加训练案例成功: {case.id}")
        
        return jsonify({
            'success': True,
            'case_id': case.id,
            'message': '训练案例添加成功'
        })
        
    except Exception as e:
        logger.error(f"添加训练案例失败: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@ai_training_bp.route('/feedback', methods=['POST'])
def submit_feedback():
    """提交AI分析反馈"""
    try:
        data = request.json
        
        # 验证必需字段
        if 'analysis_id' not in data or 'feedback_type' not in data:
            return jsonify({'success': False, 'error': '缺少必需字段'}), 400
        
        analysis_id = data['analysis_id']
        
        # 查询原始分析结果
        analysis = AIAnalysisResult.query.get(analysis_id)
        if not analysis:
            return jsonify({'success': False, 'error': '分析结果不存在'}), 404
        
        # 创建反馈记录
        feedback = AIFeedback(
            analysis_id=analysis_id,
            original_category=analysis.category,
            original_reason=analysis.reason,
            original_suggestion=analysis.suggestion,
            feedback_type=data['feedback_type'],
            corrected_category=data.get('corrected_category'),
            corrected_reason=data.get('corrected_reason'),
            corrected_suggestion=data.get('corrected_suggestion'),
            feedback_comment=data.get('feedback_comment'),
            user_name=data.get('user_name', 'anonymous'),
            status='pending'
        )
        
        db.session.add(feedback)
        
        # 如果反馈类型是incorrect且提供了纠正信息，自动创建训练案例
        if data['feedback_type'] == 'incorrect' and data.get('corrected_category'):
            training_case = AITrainingCase(
                script_id=analysis.script_id,
                execution_id=analysis.execution_id,
                script_name=analysis.script.script_name if analysis.script else None,
                error_message=analysis.error_message,
                log_excerpt=analysis.log_excerpt,
                correct_category=data['corrected_category'],
                correct_reason=data.get('corrected_reason', ''),
                correct_suggestion=data.get('corrected_suggestion'),
                annotator=data.get('user_name', 'anonymous'),
                annotation_date=datetime.now(),
                source='feedback',
                confidence=0.9  # 用户反馈的置信度稍低
            )
            db.session.add(training_case)
        
        db.session.commit()
        
        logger.info(f"提交反馈成功: analysis_id={analysis_id}, type={data['feedback_type']}")
        
        return jsonify({
            'success': True,
            'feedback_id': feedback.id,
            'message': '反馈提交成功'
        })
        
    except Exception as e:
        logger.error(f"提交反馈失败: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@ai_training_bp.route('/feedback', methods=['GET'])
def get_feedback_list():
    """获取反馈列表"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        status = request.args.get('status')
        feedback_type = request.args.get('feedback_type')
        
        query = AIFeedback.query
        
        if status:
            query = query.filter_by(status=status)
        if feedback_type:
            query = query.filter_by(feedback_type=feedback_type)
        
        pagination = query.order_by(desc(AIFeedback.created_at)).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        feedbacks = [{
            'id': fb.id,
            'analysis_id': fb.analysis_id,
            'original_category': fb.original_category,
            'original_reason': fb.original_reason,
            'feedback_type': fb.feedback_type,
            'corrected_category': fb.corrected_category,
            'corrected_reason': fb.corrected_reason,
            'feedback_comment': fb.feedback_comment,
            'user_name': fb.user_name,
            'status': fb.status,
            'created_at': fb.created_at.isoformat() if fb.created_at else None
        } for fb in pagination.items]
        
        return jsonify({
            'success': True,
            'feedbacks': feedbacks,
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        })
        
    except Exception as e:
        logger.error(f"获取反馈列表失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@ai_training_bp.route('/knowledge', methods=['GET'])
def get_knowledge_base():
    """获取知识库列表"""
    try:
        category = request.args.get('category')
        is_active = request.args.get('is_active', type=bool)
        
        query = AIKnowledgeBase.query
        
        if category:
            query = query.filter_by(category=category)
        if is_active is not None:
            query = query.filter_by(is_active=is_active)
        
        rules = query.order_by(desc(AIKnowledgeBase.priority)).all()
        
        knowledge = [{
            'id': rule.id,
            'rule_name': rule.rule_name,
            'rule_type': rule.rule_type,
            'category': rule.category,
            'pattern': rule.pattern,
            'description': rule.description,
            'priority': rule.priority,
            'confidence': rule.confidence,
            'match_count': rule.match_count,
            'success_count': rule.success_count,
            'accuracy': rule.accuracy,
            'is_active': rule.is_active,
            'created_at': rule.created_at.isoformat() if rule.created_at else None
        } for rule in rules]
        
        return jsonify({
            'success': True,
            'knowledge': knowledge,
            'total': len(knowledge)
        })
        
    except Exception as e:
        logger.error(f"获取知识库失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@ai_training_bp.route('/knowledge', methods=['POST'])
def add_knowledge_rule():
    """添加知识库规则"""
    try:
        data = request.json
        
        # 验证必需字段
        required_fields = ['rule_name', 'rule_type', 'category']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'error': f'缺少必需字段: {field}'}), 400
        
        rule = AIKnowledgeBase(
            rule_name=data['rule_name'],
            rule_type=data['rule_type'],
            category=data['category'],
            pattern=data.get('pattern'),
            description=data.get('description'),
            example_input=data.get('example_input'),
            example_output=data.get('example_output'),
            priority=data.get('priority', 0),
            confidence=data.get('confidence', 0.8),
            source=data.get('source', 'manual'),
            is_active=data.get('is_active', True)
        )
        
        db.session.add(rule)
        db.session.commit()
        
        logger.info(f"添加知识库规则成功: {rule.id}")
        
        return jsonify({
            'success': True,
            'rule_id': rule.id,
            'message': '知识库规则添加成功'
        })
        
    except Exception as e:
        logger.error(f"添加知识库规则失败: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@ai_training_bp.route('/stats', methods=['GET'])
def get_training_stats():
    """获取训练统计信息"""
    try:
        # 训练案例统计
        total_cases = AITrainingCase.query.count()
        cases_by_category = db.session.query(
            AITrainingCase.correct_category,
            func.count(AITrainingCase.id)
        ).group_by(AITrainingCase.correct_category).all()
        
        cases_by_source = db.session.query(
            AITrainingCase.source,
            func.count(AITrainingCase.id)
        ).group_by(AITrainingCase.source).all()
        
        # 反馈统计
        total_feedback = AIFeedback.query.count()
        feedback_by_type = db.session.query(
            AIFeedback.feedback_type,
            func.count(AIFeedback.id)
        ).group_by(AIFeedback.feedback_type).all()
        
        # 知识库统计
        total_rules = AIKnowledgeBase.query.count()
        active_rules = AIKnowledgeBase.query.filter_by(is_active=True).count()
        
        return jsonify({
            'success': True,
            'stats': {
                'training_cases': {
                    'total': total_cases,
                    'by_category': dict(cases_by_category),
                    'by_source': dict(cases_by_source)
                },
                'feedback': {
                    'total': total_feedback,
                    'by_type': dict(feedback_by_type)
                },
                'knowledge_base': {
                    'total': total_rules,
                    'active': active_rules
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取训练统计失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@ai_training_bp.route('/export', methods=['GET'])
def export_training_data():
    """导出训练数据"""
    try:
        export_type = request.args.get('type', 'cases')  # cases, feedback, knowledge
        
        if export_type == 'cases':
            cases = AITrainingCase.query.all()
            data = [{
                'script_name': case.script_name,
                'error_message': case.error_message,
                'log_excerpt': case.log_excerpt,
                'correct_category': case.correct_category,
                'correct_reason': case.correct_reason,
                'correct_suggestion': case.correct_suggestion,
                'confidence': case.confidence,
                'source': case.source
            } for case in cases]
        
        elif export_type == 'knowledge':
            rules = AIKnowledgeBase.query.filter_by(is_active=True).all()
            data = [{
                'rule_name': rule.rule_name,
                'rule_type': rule.rule_type,
                'category': rule.category,
                'pattern': rule.pattern,
                'description': rule.description,
                'priority': rule.priority,
                'confidence': rule.confidence
            } for rule in rules]
        
        else:
            return jsonify({'success': False, 'error': '不支持的导出类型'}), 400
        
        return jsonify({
            'success': True,
            'data': data,
            'count': len(data)
        })
        
    except Exception as e:
        logger.error(f"导出训练数据失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@ai_training_bp.route('/cases/<int:case_id>', methods=['DELETE'])
def delete_training_case(case_id):
    """删除训练案例"""
    try:
        case = AITrainingCase.query.get(case_id)
        
        if not case:
            return jsonify({'success': False, 'error': '训练案例不存在'}), 404
        
        db.session.delete(case)
        db.session.commit()
        
        logger.info(f"删除训练案例成功: {case_id}")
        
        return jsonify({
            'success': True,
            'message': '训练案例删除成功'
        })
        
    except Exception as e:
        logger.error(f"删除训练案例失败: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@ai_training_bp.route('/knowledge/<int:rule_id>', methods=['DELETE'])
def delete_knowledge_rule(rule_id):
    """删除知识库规则"""
    try:
        rule = AIKnowledgeBase.query.get(rule_id)
        
        if not rule:
            return jsonify({'success': False, 'error': '知识库规则不存在'}), 404
        
        db.session.delete(rule)
        db.session.commit()
        
        logger.info(f"删除知识库规则成功: {rule_id}")
        
        return jsonify({
            'success': True,
            'message': '知识库规则删除成功'
        })
        
    except Exception as e:
        logger.error(f"删除知识库规则失败: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@ai_training_bp.route('/knowledge/<int:rule_id>/toggle', methods=['POST'])
def toggle_knowledge_rule(rule_id):
    """启用/禁用知识库规则"""
    try:
        rule = AIKnowledgeBase.query.get(rule_id)
        
        if not rule:
            return jsonify({'success': False, 'error': '知识库规则不存在'}), 404
        
        rule.is_active = not rule.is_active
        db.session.commit()
        
        status = '启用' if rule.is_active else '禁用'
        logger.info(f"{status}知识库规则成功: {rule_id}")
        
        return jsonify({
            'success': True,
            'is_active': rule.is_active,
            'message': f'知识库规则已{status}'
        })
        
    except Exception as e:
        logger.error(f"切换知识库规则状态失败: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@ai_training_bp.route('/feedback/<int:feedback_id>', methods=['DELETE'])
def delete_feedback(feedback_id):
    """删除反馈记录"""
    try:
        feedback = AIFeedback.query.get(feedback_id)
        
        if not feedback:
            return jsonify({'success': False, 'error': '反馈记录不存在'}), 404
        
        db.session.delete(feedback)
        db.session.commit()
        
        logger.info(f"删除反馈记录成功: {feedback_id}")
        
        return jsonify({
            'success': True,
            'message': '反馈记录删除成功'
        })
        
    except Exception as e:
        logger.error(f"删除反馈记录失败: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@ai_training_bp.route('/parse_case_description', methods=['POST'])
def parse_case_description():
    """使用AI解析自然语言案例描述"""
    try:
        data = request.json
        description = data.get('description', '')
        category = data.get('category', '')
        
        if not description:
            return jsonify({'success': False, 'error': '描述不能为空'}), 400
        
        # 调用AI解析
        from ai_analysis_service_v2 import ai_service_v2
        
        prompt = f"""你是一个测试失败分析专家。请将以下自然语言描述解析为结构化的失败原因和修复建议。

失败类别: {category}

自然语言描述:
{description}

请提取出：
1. 失败原因（简洁明了，50字以内）
2. 修复建议（具体可操作，100字以内）

返回JSON格式：
{{
    "reason": "失败原因",
    "suggestion": "修复建议"
}}

注意：
- reason要直接指出问题所在
- suggestion要给出具体的解决方案
- 保持简洁专业
"""
        
        response = ai_service_v2._call_ai_api(prompt)
        
        if response:
            # 解析AI返回的JSON
            import json
            import re
            
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = response[start_idx:end_idx]
                result = json.loads(json_str)
                
                if 'reason' in result:
                    return jsonify({
                        'success': True,
                        'reason': result.get('reason', ''),
                        'suggestion': result.get('suggestion', '')
                    })
        
        return jsonify({
            'success': False,
            'error': 'AI解析失败'
        }), 500
        
    except Exception as e:
        logger.error(f"解析案例描述失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500
